import random
import statistics
import time

import numpy as np
import pytest

from phuse.chunker import Chunk, chunk_source
from phuse.embedder import HashEmbedder
from phuse.query import Searcher
from phuse.store import Store

ONE_MEGABYTE = 1_048_576
CHUNK_BUDGET_SECONDS = 1.0
QUERY_BUDGET_SECONDS = 0.5
INDEX_CHUNKS = 50_000

CPP_UNIT = b"""
namespace demo {
/// Adds two numbers.
int add(int a, int b) {
    int total = a + b;
    return total;
}
class Counter {
public:
    void bump() { ++value_; }
private:
    int value_ = 0;
};
}
"""

PYTHON_UNIT = b'''
class Counter:
    """Counts things."""

    def bump(self, step: int) -> int:
        self.value += step
        return self.value


def add(a: int, b: int) -> int:
    """Add two numbers."""
    total = a + b
    return total
'''


def _median_seconds(call, runs=3):
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        call()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def _source_of_size(unit: bytes, size: int) -> bytes:
    return unit * (size // len(unit))


@pytest.mark.parametrize(
    "path,unit", [("big.cpp", CPP_UNIT), ("big.py", PYTHON_UNIT)], ids=["cpp", "python"]
)
# tests: REQ-CHUNKING-14
def test_one_megabyte_file_is_chunked_within_the_budget(path, unit):
    source = _source_of_size(unit, ONE_MEGABYTE)
    assert 0.9 * ONE_MEGABYTE <= len(source) <= ONE_MEGABYTE
    result = chunk_source(path, source)
    assert result.chunks and result.error is None
    assert _median_seconds(lambda: chunk_source(path, source)) <= CHUNK_BUDGET_SECONDS


def _chunk(index: int, words: list[str]) -> Chunk:
    text = " ".join(random.Random(index).choices(words, k=12))
    return Chunk(
        path=f"src/file{index // 20}.cpp", line_start=1, line_end=2, kind="function",
        symbol=f"ns::fn{index}", context=["ns"], signature=f"void fn{index}()",
        doc_comment="", text=text, embed_text=text,
    )


# tests: REQ-QUERY-10
def test_top_ten_query_over_fifty_thousand_chunks_is_within_the_budget(tmp_path):
    rng = np.random.default_rng(7)
    words = [f"word{i}" for i in range(500)]
    store = Store(tmp_path / "perf.db")
    embedder = HashEmbedder()
    per_file = 20
    for first in range(0, INDEX_CHUNKS, per_file):
        chunks = [_chunk(i, words) for i in range(first, first + per_file)]
        vectors = rng.standard_normal((per_file, embedder.dim)).astype(np.float32)
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        store.replace_file(chunks[0].path, "sha", "2026-01-01T00:00:00Z", chunks, vectors, [])
    store.rebuild_vocab()
    assert store.counts()["chunks"] == INDEX_CHUNKS
    searcher = Searcher(store, embedder)
    searcher.search("word12 word77 fn4000", k=10)
    assert _median_seconds(lambda: searcher.search("word12 word77 fn4000", k=10)) <= QUERY_BUDGET_SECONDS
    store.close()
