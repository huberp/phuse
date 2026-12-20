"""Embedding backends: ONNX models (semantic) and deterministic hashing (fallback/test)."""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

import numpy as np

DEFAULT_MODEL = "all-MiniLM-L6-v2"
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

# the single place that pairs a model with its files, dimension, and query prefix.
# min_sim is model-specific: adding a model or changing model parameters
# (query prefix, context length, quantization) shifts the cosine distribution and
# requires re-tuning the entry's min_sim
MODEL_REGISTRY = {
    "all-MiniLM-L6-v2": {
        "repo": "Xenova/all-MiniLM-L6-v2",
        "files": {
            "tokenizer.json": "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/tokenizer.json",
            "model_quantized.onnx": "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/onnx/model_quantized.onnx",
        },
        "dim": 384,
        "max_seq": 256,
        "query_prefix": "",
        "min_sim": 0.30,
    },
    "bge-small-en-v1.5": {
        "repo": "Xenova/bge-small-en-v1.5",
        "files": {
            "tokenizer.json": "https://huggingface.co/Xenova/bge-small-en-v1.5/resolve/main/tokenizer.json",
            "model_quantized.onnx": "https://huggingface.co/Xenova/bge-small-en-v1.5/resolve/main/onnx/model_quantized.onnx",
        },
        "dim": 384,
        "max_seq": 512,
        "query_prefix": BGE_QUERY_PREFIX,
        "min_sim": 0.55,
    },
}

MODEL_NAME = DEFAULT_MODEL
MODEL_FILES = dict(MODEL_REGISTRY[DEFAULT_MODEL]["files"])
EMBED_DIM = 384
BATCH = 32


# implements: REQ-MODELSELECTION-4, D-PHUSE-30
def config_path() -> Path:
    # the selected model is global intent, one selection for all repos
    return Path.home() / ".cache" / "phuse" / "config.json"


# implements: REQ-MODELSELECTION-2
def selected_model() -> str:
    p = config_path()
    if not p.exists():
        return DEFAULT_MODEL
    try:
        name = json.loads(p.read_text(encoding="utf-8"))["model"]
    except (ValueError, KeyError):
        return DEFAULT_MODEL
    if name not in MODEL_REGISTRY:
        raise ValueError(f"unknown model '{name}' in {p}; known models: {', '.join(sorted(MODEL_REGISTRY))}")
    return name


# implements: REQ-MODELSELECTION-4
def write_selected_model(name: str) -> None:
    if name not in MODEL_REGISTRY:
        raise ValueError(f"unknown model '{name}'; known models: {', '.join(sorted(MODEL_REGISTRY))}")
    p = config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"model": name}), encoding="utf-8")


def models_dir(name: str | None = None) -> Path:
    return Path.home() / ".cache" / "phuse" / "models" / (name or DEFAULT_MODEL)


def model_present(model_dir: Path | None = None) -> bool:
    d = model_dir or models_dir()
    return (d / "tokenizer.json").exists() and (d / "model_quantized.onnx").exists()


# implements: REQ-EMBEDDINGS-2, REQ-MODELSELECTION-3, D-PHUSE-7
def download_model(model_dir: Path | None = None, name: str | None = None) -> Path:
    spec = MODEL_REGISTRY[name or DEFAULT_MODEL]
    d = model_dir or models_dir(name)
    d.mkdir(parents=True, exist_ok=True)
    for fname, url in spec["files"].items():
        target = d / fname
        if target.exists() and target.stat().st_size > 0:
            continue
        tmp = target.with_suffix(target.suffix + ".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(target)
    return d


# implements: REQ-EMBEDDINGS-3, REQ-QUERY-8, REQ-QUERY-9, D-PHUSE-8, D-PHUSE-33
class HashEmbedder:
    """Deterministic feature-hashing embedder. Not semantic; used for tests and degraded mode."""

    id = "hash"
    dim = EMBED_DIM
    # measured on this repository, relevant 0.23-0.54 / irrelevant 0.07-0.18
    min_sim = 0.20

    def embed_batch(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, text in enumerate(texts):
            for token in text.lower().split():
                for sub in (token, token[:8]):
                    h = int.from_bytes(hashlib.sha1(sub.encode()).digest()[:8], "little")
                    idx = h % self.dim
                    sign = 1.0 if (h >> 63) & 1 == 0 else -1.0
                    out[i, idx] += sign
            norm = np.linalg.norm(out[i])
            if norm > 0:
                out[i] /= norm
        return out

    def embed_query(self, texts: list[str]) -> np.ndarray:
        return self.embed_batch(texts)


# implements: REQ-EMBEDDINGS-1, REQ-MODELSELECTION-1, REQ-MODELSELECTION-3, REQ-QUERY-8, REQ-QUERY-9
# implements: D-PHUSE-7, D-PHUSE-29, D-PHUSE-33
class OnnxEmbedder:
    """Registry-backed ONNX embedder, mean pooling, L2-normalized."""

    def __init__(self, name: str = DEFAULT_MODEL, model_dir: Path | None = None):
        spec = MODEL_REGISTRY[name]
        self.id = name
        self.dim = spec["dim"]
        self.query_prefix = spec["query_prefix"]
        self.min_sim = spec["min_sim"]
        from tokenizers import Tokenizer

        d = model_dir or models_dir(name)
        self.tokenizer = Tokenizer.from_file(str(d / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=spec["max_seq"])
        self.tokenizer.enable_padding()
        import onnxruntime as ort

        self.session = ort.InferenceSession(
            str(d / "model_quantized.onnx"), providers=["CPUExecutionProvider"]
        )
        self.input_names = {i.name for i in self.session.get_inputs()}

    def embed_batch(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for start in range(0, len(texts), BATCH):
            batch = texts[start : start + BATCH]
            enc = self.tokenizer.encode_batch(batch)
            ids = np.array([e.ids for e in enc], dtype=np.int64)
            mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
            feeds = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in self.input_names:
                feeds["token_type_ids"] = np.zeros_like(ids)
            hidden = self.session.run(None, feeds)[0]
            mask_f = mask[:, :, None].astype(np.float32)
            summed = (hidden * mask_f).sum(axis=1)
            counts = np.clip(mask_f.sum(axis=1), 1e-9, None)
            pooled = summed / counts
            norms = np.clip(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9, None)
            out[start : start + len(batch)] = (pooled / norms).astype(np.float32)
        return out

    def embed_query(self, texts: list[str]) -> np.ndarray:
        # the registry query prefix applies to queries only, never to chunk embeddings
        if self.query_prefix:
            texts = [self.query_prefix + t for t in texts]
        return self.embed_batch(texts)


class MiniLmOnnxEmbedder(OnnxEmbedder):
    """sentence-transformers/all-MiniLM-L6-v2 via ONNX Runtime (default model)."""

    def __init__(self, model_dir: Path | None = None):
        super().__init__(DEFAULT_MODEL, model_dir)


def load_embedder(model_dir: Path | None = None, name: str | None = None) -> object:
    name = name or selected_model()
    d = model_dir or models_dir(name)
    if model_present(d):
        try:
            return OnnxEmbedder(name, d)
        except Exception:
            pass
    return HashEmbedder()
