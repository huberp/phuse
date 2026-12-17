"""Model contract tests: default model (REQ-EMBEDDINGS-1) and setup (REQ-EMBEDDINGS-2)."""

from pathlib import Path

import pytest

from phuse import embedder
from phuse.embedder import (
    EMBED_DIM,
    MODEL_FILES,
    MODEL_NAME,
    download_model,
    model_present,
    models_dir,
)


def test_default_model_contract():
    assert MODEL_NAME == "all-MiniLM-L6-v2"
    assert EMBED_DIM == 384
    assert set(MODEL_FILES) == {"tokenizer.json", "model_quantized.onnx"}
    assert "model_quantized.onnx" in MODEL_FILES["model_quantized.onnx"]
    assert models_dir() == Path.home() / ".cache" / "phuse" / "models" / MODEL_NAME


def test_model_present_requires_both_files(tmp_path):
    assert not model_present(tmp_path)
    (tmp_path / "tokenizer.json").write_text("{}")
    assert not model_present(tmp_path)
    (tmp_path / "model_quantized.onnx").write_bytes(b"weights")
    assert model_present(tmp_path)


def test_setup_skips_existing_files(tmp_path, monkeypatch):
    tok = tmp_path / "tokenizer.json"
    model = tmp_path / "model_quantized.onnx"
    tok.write_text('{"existing": true}')
    model.write_bytes(b"existing-weights")

    def fail_download(url, target):
        raise AssertionError(f"network download attempted for {url}")

    monkeypatch.setattr(embedder.urllib.request, "urlretrieve", fail_download)
    d = download_model(model_dir=tmp_path)
    assert d == tmp_path
    assert tok.read_text() == '{"existing": true}'
    assert model.read_bytes() == b"existing-weights"


def test_setup_downloads_missing_files(tmp_path, monkeypatch):
    def fake_download(url, target):
        target.write_bytes(b"fake-" + Path(url).name.encode())

    monkeypatch.setattr(embedder.urllib.request, "urlretrieve", fake_download)
    d = download_model(model_dir=tmp_path)
    assert (d / "tokenizer.json").read_bytes() == b"fake-tokenizer.json"
    assert (d / "model_quantized.onnx").read_bytes() == b"fake-model_quantized.onnx"
    assert model_present(d)


def test_real_model_is_minilm_384_normalized():
    pytest.importorskip("onnxruntime")
    pytest.importorskip("tokenizers")
    if not model_present():
        pytest.skip("model not downloaded; run `phuse setup`")
    from phuse.embedder import MiniLmOnnxEmbedder

    emb = MiniLmOnnxEmbedder()
    vecs = emb.embed_batch(["semantic code search over a codebase"])
    assert vecs.shape == (1, 384)
    assert abs(float((vecs[0] ** 2).sum()) - 1.0) < 1e-3
