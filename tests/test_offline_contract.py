"""Offline contract tests: network prohibition (REQ-SCOPE-1) and incremental
indexing behavior (REQ-INDEXING-2/3)."""

from pathlib import Path

import pytest

from phuse.cli import EXIT_ERROR, main
from phuse import embedder
from phuse.embedder import HashEmbedder
from phuse.indexer import index_repo
from phuse.store import Store

from test_phuse import CPP, GUIDE_MD, SPEC_MD


@pytest.fixture()
def no_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise OSError("network access blocked (REQ-SCOPE-1)")

    import socket
    import urllib.request

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    monkeypatch.setattr(urllib.request, "urlopen", blocked)
    monkeypatch.setattr(urllib.request, "urlretrieve", blocked)


@pytest.fixture()
def offline_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "index.cpp").write_bytes(CPP)
    (repo / "spec").mkdir()
    (repo / "spec" / "state.md").write_text(SPEC_MD)
    (repo / "docs").mkdir()
    (repo / "docs" / "guide.md").write_text(GUIDE_MD)
    return repo


def cli(args: list[str], repo: Path, db: Path) -> int:
    return main([*args, "--db", str(db), "--repo", str(repo)])


# tests: REQ-SCOPE-1
def test_cli_commands_run_without_network(no_network, offline_repo, tmp_path):
    db = tmp_path / "idx.db"
    assert cli(["index"], offline_repo, db) == 0
    assert cli(["status"], offline_repo, db) == 0
    assert cli(["q", "ChunkStore", "--no-correct", "--no-expand"], offline_repo, db) == 0
    assert cli(["sym", "ChunkStore"], offline_repo, db) == 0
    out = tmp_path / "g.graphml"
    assert cli(["graph", "--out", str(out)], offline_repo, db) == 0
    assert out.exists()


def test_setup_failure_is_reported_as_error(no_network, monkeypatch, offline_repo, tmp_path):
    import urllib.request

    db = tmp_path / "idx.db"
    Store(db).close()
    empty_model_dir = tmp_path / "models"
    monkeypatch.setattr(embedder, "models_dir", lambda: empty_model_dir)
    monkeypatch.setattr(urllib.request, "urlretrieve", lambda *a, **k: None)
    assert cli(["setup"], offline_repo, db) == EXIT_ERROR


class CountingEmbedder:
    dim = HashEmbedder.dim

    def __init__(self):
        self.batches = 0

    def embed_batch(self, texts):
        if texts:
            self.batches += 1
        return HashEmbedder().embed_batch(texts)


# tests: REQ-INDEXING-2
def test_full_reindex_rebuilds_every_file(offline_repo, tmp_path):
    db = tmp_path / "idx.db"
    store = Store(db)
    counter = CountingEmbedder()
    try:
        first = index_repo(offline_repo, store, counter, full=True)
        assert first["changed"] == first["total_files"]
        assert counter.batches >= 1
        batches_after_initial = counter.batches
        files = set(store.all_file_hashes())
        assert len(files) == first["total_files"]

        second = index_repo(offline_repo, store, counter)
        assert second["changed"] == 0
        assert set(store.all_file_hashes()) == files
        assert counter.batches == batches_after_initial

        third = index_repo(offline_repo, store, counter, full=True)
        assert third["changed"] == len(files)
        assert counter.batches > batches_after_initial
    finally:
        store.close()


# tests: REQ-INDEXING-3
def test_deleted_file_removed_from_index(offline_repo, tmp_path):
    db = tmp_path / "idx.db"
    store = Store(db)
    try:
        index_repo(offline_repo, store, HashEmbedder(), full=True)
        assert "src/index.cpp" in store.all_file_hashes()
        (offline_repo / "src" / "index.cpp").unlink()
        index_repo(offline_repo, store, HashEmbedder())
        assert "src/index.cpp" not in store.all_file_hashes()
        assert store.conn.execute(
            "SELECT COUNT(*) FROM chunks WHERE path = 'src/index.cpp'"
        ).fetchone()[0] == 0
        assert store.conn.execute(
            "SELECT COUNT(*) FROM edges WHERE path = 'src/index.cpp'"
        ).fetchone()[0] == 0
    finally:
        store.close()
