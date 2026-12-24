import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from phuse.chunker import chunk_source
from phuse.cli import main
from phuse.embedder import HashEmbedder
from phuse.graph import export_graphml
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
// tests: REQ-DEMO-2
class ChunkStore {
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

PY_TEST = """# tests: REQ-DEMO-2
def test_store_chunks():
    assert True

# tests: REQ-DEMO-1, REQ-DEMO-2
def test_both():
    assert True
"""

CITATION_TARGETS = [
    ("D-DEMO-1", "docs/design/details.md", "implements"),
    ("REQ-DEMO-1", "docs/spec/details.md", "tests"),
    ("S-DEMO-1", "docs/spec/details.md", "implements"),
]
REQUIREMENT = "REQ-DEMO-1"
IMPL_EDGE = ("src::b::store_chunks", "REQ-DEMO-1", "implements")
MARKER_TEXT = [
    'def explain():\n    """Write phuse-fixture: begin and phuse-fixture: end."""\n',
    'def explain():\n    """Fixture markers.\n\n    phuse-fixture: begin\n    """\n',
    'BEGIN = "phuse-fixture: begin"\n',
]
FIXTURE_BLOCKS = [
    ("src/b.py", "# phuse-fixture: begin\n" + PY_IMPL + "# phuse-fixture: end\n"
     "# implements: REQ-DEMO-2\ndef after_block():\n    pass\n",
     {("src::b::after_block", "REQ-DEMO-2", "implements")}),
    ("src/a.cpp", "// phuse-fixture: begin\n" + CPP_CITED.decode() + "// phuse-fixture: end\n",
     set()),
]
MARKED_CITATION = "# implements: REQ-DEMO-1  # phuse-fixture\ndef store_chunks(items):\n    return items\n"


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
    code_symbol = results[0]["symbol"]
    assert f"{code_symbol} --implements--> REQ-DEMO-1" in via
    spec_id, spec_symbol = store.conn.execute(
        "SELECT id, symbol FROM chunks WHERE symbol LIKE '%Chunk storage'"
    ).fetchone()
    assert (code_symbol, "implements", False) in store.neighbors(spec_symbol, spec_id)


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


def _citation_graph(store, out, kind="all"):
    export_graphml(store, out, kind=kind, rels=["implements", "tests"])
    ns = {"g": "http://graphml.graphdrawing.org/xmlns"}
    graph = ET.parse(out)
    edges = {
        (edge.attrib["target"], edge.findtext("g:data[@key='e_rel']", namespaces=ns))
        for edge in graph.findall(".//g:edge", ns)
    }
    externals = graph.findall(".//g:node/g:data[@key='n_kind'][.='external']", ns)
    return edges, externals


# tests: REQ-RELATIONSHIPS-7, REQ-GRAPHEXPORT-6, REQ-GRAPHEXPORT-7, REQ-PROSE-3
@pytest.mark.parametrize(("anchor", "definition", "rel"), CITATION_TARGETS)
def test_citation_endpoints_use_definition(tmp_path: Path, capsys, anchor, definition, rel):
    mention = "docs/design/Design-Index.md"
    code = "src/b.py"
    store = _indexed(tmp_path, {
        mention: f"## Directorycatalog\n\n| Anchor |\n| --- |\n| {anchor} |\n",
        definition: f"## {anchor}: Definitiveterm\n",
        code: f"# {rel}: {anchor}\ndef store_chunks(items):\n    return items\n",
    })
    expected_id, = store.conn.execute(
        "SELECT id FROM chunks WHERE signature LIKE ? AND path = ?",
        ("%Definitiveterm", definition),
    ).fetchone()

    forward, _ = search(store, HashEmbedder(), "store_chunks items", k=1, correct=False)
    assert forward[0]["path"] == code
    code_symbol = forward[0]["symbol"]
    assert [(r["id"], r["via"]) for r in forward if r["via"]] == [
        (expected_id, f"{code_symbol} --{rel}--> {anchor}"),
    ]
    reverse, _ = search(store, HashEmbedder(), "Definitiveterm", k=1, correct=False)
    assert reverse[0]["id"] == expected_id
    assert [(r["path"], r["via"]) for r in reverse if r["via"]] == [
        (code, f"{code_symbol} --{rel}--> {anchor}: Definitiveterm"),
    ]
    unrelated, _ = search(store, HashEmbedder(), "Directorycatalog", k=1, correct=False)
    assert unrelated[0]["path"] == mention
    assert not any(r["via"] for r in unrelated)

    out = tmp_path / "g.graphml"
    assert _citation_graph(store, out) == ({(str(expected_id), rel)}, [])
    for kind in ("spec", "code"):
        assert _citation_graph(store, out, kind) == (set(), [])

    assert main(["sym", anchor, "--no-refresh", "--json",
                 "--repo", str(tmp_path / "repo"), "--db", str(tmp_path / "index.db")]) == 0
    paths = [r["path"] for r in json.loads(capsys.readouterr().out)["results"]]
    assert paths == [mention, definition]


# tests: REQ-RELATIONSHIPS-7, REQ-GRAPHEXPORT-6
@pytest.mark.parametrize("definitions", [0, 2])
def test_citation_targets_without_unique_definition(tmp_path: Path, definitions):
    store = _indexed(tmp_path, {
        "docs/design/wrong.md": f"## {REQUIREMENT}: Wrong directory\n",
        "docs/spec/mention.md": f"## Mentions {REQUIREMENT}: Not the heading prefix\n",
        "src/b.py": PY_IMPL,
        **{f"docs/spec/duplicate-{i}.md": f"## {REQUIREMENT}: Duplicate\n"
           for i in range(definitions)},
    })
    assert store.conn.execute("SELECT dst FROM edges WHERE rel = 'implements'").fetchall() == [
        (REQUIREMENT,),
    ]
    hits, _ = search(store, HashEmbedder(), "store_chunks items", k=1, correct=False)
    assert len(hits) == 1
    assert hits[0]["path"] == "src/b.py"
    if definitions:
        hits, _ = search(store, HashEmbedder(), "Duplicate", k=1, correct=False)
        assert len(hits) == 1
        assert hits[0]["symbol"] == f"{REQUIREMENT}: Duplicate"
    assert _citation_graph(store, tmp_path / "g.graphml") == (set(), [])


def _edges(tmp_path: Path, files) -> set[tuple[str, str, str]]:
    store = _indexed(tmp_path, files)
    return set(store.conn.execute("SELECT src, dst, rel FROM edges WHERE rel IN ('implements', 'tests')"))


# tests: REQ-RELATIONSHIPS-8
@pytest.mark.parametrize("prefix", MARKER_TEXT)
def test_marker_text_outside_comments_keeps_citations(tmp_path: Path, prefix):
    assert _edges(tmp_path, {"src/b.py": prefix + "\n" + PY_IMPL}) == {IMPL_EDGE}


# tests: REQ-RELATIONSHIPS-8
@pytest.mark.parametrize(("path", "source", "expected"), FIXTURE_BLOCKS)
def test_fixture_block_suppresses_citations(tmp_path: Path, path, source, expected):
    assert _edges(tmp_path, {path: source}) == expected


# tests: REQ-RELATIONSHIPS-8
def test_marked_citation_comment_emits_no_edge(tmp_path: Path):
    assert _edges(tmp_path, {"src/b.py": MARKED_CITATION}) == set()
