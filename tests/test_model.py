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


# tests: REQ-EMBEDDINGS-1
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


# tests: REQ-EMBEDDINGS-2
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


# tests: REQ-EMBEDDINGS-2
def test_setup_downloads_missing_files(tmp_path, monkeypatch):
    def fake_download(url, target):
        target.write_bytes(b"fake-" + Path(url).name.encode())

    monkeypatch.setattr(embedder.urllib.request, "urlretrieve", fake_download)
    d = download_model(model_dir=tmp_path)
    assert (d / "tokenizer.json").read_bytes() == b"fake-tokenizer.json"
    assert (d / "model_quantized.onnx").read_bytes() == b"fake-model_quantized.onnx"
    assert model_present(d)


# tests: REQ-EMBEDDINGS-1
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


def _fake_download(url, target):
    target.write_bytes(b"fake-" + Path(url).name.encode())


# tests: REQ-MODELSELECTION-1
def test_model_registry_contains_defaults():
    # REQ-MODELSELECTION-1: registry maps name to files, dimension, query prefix
    reg = embedder.MODEL_REGISTRY
    for name in ("all-MiniLM-L6-v2", "bge-small-en-v1.5"):
        assert name in reg
        assert reg[name]["dim"] == 384
        urls = reg[name]["files"]
        assert set(urls) == {"tokenizer.json", "model_quantized.onnx"}
        assert "model_quantized.onnx" in urls["model_quantized.onnx"]
    assert reg["bge-small-en-v1.5"]["query_prefix"]
    assert not reg["all-MiniLM-L6-v2"]["query_prefix"]


# tests: REQ-MODELSELECTION-2
def test_default_model_unchanged(tmp_path, monkeypatch):
    # REQ-MODELSELECTION-2: no config -> default model, hash fallback, dim 384
    monkeypatch.setenv("HOME", str(tmp_path))
    assert embedder.selected_model() == "all-MiniLM-L6-v2"
    emb = embedder.load_embedder()
    assert isinstance(emb, embedder.HashEmbedder)
    assert emb.dim == 384


# tests: REQ-MODELSELECTION-3
def test_setup_model_by_name(tmp_path, monkeypatch, capsys):
    # REQ-MODELSELECTION-3: setup --model downloads under <name>/; unknown name -> rc 2 + names
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(embedder.urllib.request, "urlretrieve", _fake_download)
    from phuse.cli import main

    assert main(["setup", "--model", "bge-small-en-v1.5"]) == 0
    d = tmp_path / ".cache" / "phuse" / "models" / "bge-small-en-v1.5"
    assert (d / "tokenizer.json").read_bytes() == b"fake-tokenizer.json"
    assert (d / "model_quantized.onnx").exists()
    assert embedder.selected_model() == "bge-small-en-v1.5"
    assert main(["setup", "--model", "nope"]) == 2
    err = capsys.readouterr().err
    assert "bge-small-en-v1.5" in err and "all-MiniLM-L6-v2" in err


# tests: REQ-MODELSELECTION-4
def test_selected_model_persists(tmp_path, monkeypatch):
    # REQ-MODELSELECTION-4: selection survives across invocations
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(embedder.urllib.request, "urlretrieve", _fake_download)
    from phuse.cli import main

    assert main(["setup", "--model", "bge-small-en-v1.5"]) == 0
    assert embedder.selected_model() == "bge-small-en-v1.5"
    assert main(["setup", "--model", "all-MiniLM-L6-v2"]) == 0
    assert embedder.selected_model() == "all-MiniLM-L6-v2"


class _FakeEmb:
    dim = 384

    def __init__(self, embedder_id):
        self.id = embedder_id

    def embed_batch(self, texts):
        import numpy as np

        return np.zeros((len(texts), 384), dtype=np.float32)

    def embed_query(self, texts):
        return self.embed_batch(texts)


# tests: REQ-MODELSELECTION-5
def test_store_rejects_foreign_model_vectors(tmp_path, monkeypatch, capsys):
    # REQ-MODELSELECTION-5: mismatch -> rc 2 + rebuild instruction; --full rebinds
    import phuse.cli as cli

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text("def foo():\n    return 1\n")
    db = tmp_path / "idx.db"
    monkeypatch.setattr(cli, "_load_embedder", lambda strict: _FakeEmb("alpha"))
    assert cli.main(["index", "--repo", str(repo), "--db", str(db)]) == 0
    monkeypatch.setattr(cli, "_load_embedder", lambda strict: _FakeEmb("beta"))
    assert cli.main(["q", "foo", "--repo", str(repo), "--db", str(db)]) == 2
    assert "phuse index --full" in capsys.readouterr().err
    assert cli.main(["index", "--repo", str(repo), "--db", str(db), "--full"]) == 0
    assert cli.main(["q", "foo", "--repo", str(repo), "--db", str(db)]) in (0, 1)


def test_legacy_store_without_marker_reads_as_minilm(tmp_path, monkeypatch):
    # D-PHUSE-31: a store without a marker predates the meta table; only MiniLM
    # has ever written it, so a MiniLM embedder must pass without a rebuild
    import sqlite3

    import phuse.cli as cli

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text("def foo():\n    return 1\n")
    db = tmp_path / "idx.db"
    monkeypatch.setattr(cli, "_load_embedder", lambda strict: _FakeEmb("alpha"))
    assert cli.main(["index", "--repo", str(repo), "--db", str(db)]) == 0
    conn = sqlite3.connect(str(db))
    conn.execute("DELETE FROM meta")
    conn.commit()
    conn.close()
    monkeypatch.setattr(cli, "_load_embedder", lambda strict: _FakeEmb("all-MiniLM-L6-v2"))
    assert cli.main(["q", "foo", "--repo", str(repo), "--db", str(db)]) in (0, 1)
