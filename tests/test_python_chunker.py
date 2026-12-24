"""Python chunker contract tests: REQ-INDEXING-6 to REQ-CHUNKING-12."""

import pytest

from phuse.chunker import chunk_source
from phuse.embedder import HashEmbedder
from phuse.indexer import index_repo, staleness_count
from phuse.store import Store

PY_STORE = '''\
"""Chunk persistence for the semantic index."""

import json
import os

from phuse.model import Chunk

MAX_RETRIES = 3


class BaseStore:
    """Persists chunks to disk."""

    def flush(self):
        raise NotImplementedError


class ChunkStore(BaseStore):
    """Stores chunks in SQLite."""

    @staticmethod
    def describe(kind):
        return f"chunk:{kind}"

    def put(self, chunk):
        self.flush()
        json.dumps(chunk)
        return ChunkStore.describe(chunk.kind)


def helper(store):
    """Helpers wrap a store."""
    fallback = BaseStore
    return ChunkStore()
'''


@pytest.fixture()
def py_repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "store.py").write_text(PY_STORE)
    cache = repo / "src" / "__pycache__"
    cache.mkdir()
    (cache / "junk.py").write_text("def junk(): pass\n")
    return repo


# tests: REQ-INDEXING-6, REQ-INDEXING-7
def test_python_file_selection(py_repo, tmp_path):
    db = tmp_path / "idx.db"
    store = Store(db)
    try:
        index_repo(py_repo, store, HashEmbedder(), full=True)
        paths = {p for (p,) in store.conn.execute("SELECT path FROM files")}
        assert "src/store.py" in paths
        assert not any("__pycache__" in p for p in paths)
        kinds = {
            k for (k,) in store.conn.execute(
                "SELECT DISTINCT kind FROM chunks WHERE path = 'src/store.py'"
            )
        }
        assert "window" not in kinds
        assert store.chunks_for_symbol("src::store::ChunkStore")[0]["path"] == "src/store.py"
        assert staleness_count(py_repo, store) == 0
        assert index_repo(py_repo, store, HashEmbedder())["changed"] == 0
    finally:
        store.close()


# tests: REQ-CHUNKING-8
def test_python_symbol_boundaries(py_repo):
    result = chunk_source("src/store.py", PY_STORE.encode())
    symbols = {c.symbol: c.kind for c in result.chunks}
    assert symbols["src::store::BaseStore"] == "class"
    assert symbols["src::store::ChunkStore"] == "class"
    assert symbols["src::store::ChunkStore::put"] == "method"
    assert symbols["src::store::ChunkStore::describe"] == "method"
    assert symbols["src::store::helper"] == "function"
    assert "src::store::MAX_RETRIES" not in symbols


# tests: REQ-CHUNKING-9
def test_python_docstrings(py_repo):
    result = chunk_source("src/store.py", PY_STORE.encode())
    by_symbol = {c.symbol: c for c in result.chunks}
    assert "Persists chunks to disk." in by_symbol["src::store::BaseStore"].doc_comment
    assert "Stores chunks in SQLite." in by_symbol["src::store::ChunkStore"].doc_comment
    assert "Helpers wrap a store." in by_symbol["src::store::helper"].doc_comment


# tests: REQ-CHUNKING-10
def test_python_preamble(py_repo):
    result = chunk_source("src/store.py", PY_STORE.encode())
    preambles = [c for c in result.chunks if c.kind == "preamble"]
    assert len(preambles) == 1
    text = preambles[0].text
    assert "Chunk persistence for the semantic index." in text
    assert "import json" in text
    assert "from phuse.model import Chunk" in text


# tests: REQ-CHUNKING-11
def test_python_decorators(py_repo):
    result = chunk_source("src/store.py", PY_STORE.encode())
    describe = {c.symbol: c for c in result.chunks}["src::store::ChunkStore::describe"]
    assert "@staticmethod" in describe.signature
    assert describe.symbol == "src::store::ChunkStore::describe"


# tests: REQ-CHUNKING-12
def test_python_edges(py_repo):
    result = chunk_source("src/store.py", PY_STORE.encode())
    edges = set(result.edges)
    assert ("src::store::ChunkStore", "BaseStore", "inherits") in edges
    assert any(
        e[0] == "src::store::ChunkStore::put" and e[2] == "calls" for e in edges
    ), edges
    assert ("src::store::helper", "BaseStore", "uses") in edges
