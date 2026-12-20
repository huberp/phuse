from pathlib import Path

from phuse.chunker import chunk_source
from phuse.embedder import HashEmbedder
from phuse.indexer import index_repo
from phuse.query import search
from phuse.store import Store

# phuse-fixture: begin
CPP_PLAIN = b"""
/// Stores chunks.
class ChunkStore {
public:
    void put(int c);
};
"""

CPP_CITED = b"""
/// Stores chunks.
// implements: REQ-DEMO-1
""" b"// tests: REQ-DEMO-2\n" b"""class ChunkStore {
public:
    void put(int c);
};
"""

SPEC = """# Demo

### REQ-DEMO-1: Chunk storage
The store keeps chunks.

### REQ-DEMO-2: Chunk checks
Checks chunk storage.
"""

PY_IMPL = """# implements: REQ-DEMO-1
@staticmethod
def store_chunks(items):
    return items
"""

PY_TEST = (
    "# tests: REQ-DEMO-2\ndef test_store_chunks():\n    assert True\n\n"
    "# tests: REQ-DEMO-1, REQ-DEMO-2\ndef test_both():\n    assert True\n"
)


def _repo(tmp_path: Path, files: dict[str, bytes | str]) -> Path:
    repo = tmp_path / "repo"
    for rel, data in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
    return repo


def _indexed(tmp_path: Path, files) -> Store:
    store = Store(tmp_path / "index.db")
    index_repo(_repo(tmp_path, files), store, HashEmbedder(), full=True)
    return store


# tests: REQ-CHUNKING-13
def test_cpp_citation_lines_stay_out_of_embedded_text():
    plain = chunk_source("src/a.cpp", CPP_PLAIN).chunks
    cited = chunk_source("src/a.cpp", CPP_CITED).chunks
    assert [c.embed_text for c in plain] == [c.embed_text for c in cited]
    assert [c.doc_comment for c in plain] == [c.doc_comment for c in cited]
    assert "Stores chunks." in cited[0].doc_comment


# tests: REQ-CHUNKING-13
def test_cpp_citation_lines_stay_out_of_fts(tmp_path: Path):
    store = _indexed(tmp_path, {"src/a.cpp": CPP_CITED})
    assert store.search_fts("implements", 5) == []


# tests: REQ-RELATIONSHIPS-7
def test_citation_comments_become_edges(tmp_path: Path):
    store = _indexed(tmp_path, {
        "src/a.cpp": CPP_CITED, "src/b.py": PY_IMPL, "tests/test_b.py": PY_TEST,
    })
    edges = set(store.conn.execute("SELECT src, dst, rel FROM edges"))
    assert ("ChunkStore", "REQ-DEMO-1", "implements") in edges
    assert ("ChunkStore", "REQ-DEMO-2", "tests") in edges
    assert ("src::b::store_chunks", "REQ-DEMO-1", "implements") in edges
    assert ("tests::test_b::test_store_chunks", "REQ-DEMO-2", "tests") in edges
    assert ("tests::test_b::test_both", "REQ-DEMO-1", "tests") in edges
    assert ("tests::test_b::test_both", "REQ-DEMO-2", "tests") in edges


# tests: REQ-RELATIONSHIPS-7
def test_citation_edges_expand_both_ways(tmp_path: Path):
    store = _indexed(tmp_path, {"docs/spec/demo.md": SPEC, "src/b.py": PY_IMPL})
    results, _ = search(store, HashEmbedder(), "store_chunks items", k=1, min_sim=0)
    via = [r["via"] for r in results if r.get("via")]
    assert any(v == "src::b::store_chunks --implements--> REQ-DEMO-1" for v in via)
    spec_symbol = store.conn.execute(
        "SELECT symbol FROM chunks WHERE symbol LIKE '%Chunk storage'"
    ).fetchone()[0]
    assert any(other == "src::b::store_chunks" and not outgoing
               for other, _, outgoing in store.neighbors(spec_symbol))


# tests: REQ-RELATIONSHIPS-7
def test_citation_edges_follow_file_changes(tmp_path: Path):
    store = Store(tmp_path / "index.db")
    repo = _repo(tmp_path, {"src/b.py": PY_IMPL})
    index_repo(repo, store, HashEmbedder(), full=True)
    (repo / "src" / "b.py").write_text(PY_IMPL.replace("# implements: REQ-DEMO-1\n", ""))
    index_repo(repo, store, HashEmbedder())
    assert store.conn.execute("SELECT COUNT(*) FROM edges WHERE rel = 'implements'").fetchone()[0] == 0


# tests: REQ-RELATIONSHIPS-7
def test_citation_edges_export_without_external_nodes(tmp_path: Path):
    import xml.etree.ElementTree as ET

    from phuse.graph import export_graphml

    store = _indexed(tmp_path, {"docs/spec/demo.md": SPEC, "src/b.py": PY_IMPL})
    out = tmp_path / "g.graphml"
    export_graphml(store, out)
    ns = "{http://graphml.graphdrawing.org/xmlns}"
    root = ET.parse(out).getroot()
    rels = [d.text for d in root.iter(f"{ns}data") if d.get("key") == "e_rel"]
    kinds = [d.text for d in root.iter(f"{ns}data") if d.get("key") == "n_kind"]
    assert "implements" in rels
    assert "external" not in kinds
# phuse-fixture: end
