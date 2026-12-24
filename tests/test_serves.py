import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from phuse.embedder import HashEmbedder
from phuse.graph import export_graphml
from phuse.indexer import index_repo
from phuse.query import search
from phuse.store import Store

# phuse-fixture: begin
INDEX = "docs/design/Design-Index.md"
DESIGN_INDEX = """# Demo design

## Decision index

| D-DEMO-1 | Store \\| decision | REQ-DEMO-1, REQ-DEMO-3 to REQ-DEMO-5 |
| D-DEMO-2 | Check decision; see D-DEMO-1 | REQ-DEMO-2, S-DEMO-1 |
| See D-DEMO-1 | Not a decision row | REQ-DEMO-6 |

## Files

| [demo.md](demo.md) | Demo | S-DEMO-1 |
"""
ROW_EDGES = {
    ("D-DEMO-1", "REQ-DEMO-1"), ("D-DEMO-1", "REQ-DEMO-3"), ("D-DEMO-1", "REQ-DEMO-4"),
    ("D-DEMO-1", "REQ-DEMO-5"), ("D-DEMO-2", "REQ-DEMO-2"),
}
SPEC = "## REQ-DEMO-1: Spectermalpha\n\nThe store keeps chunks.\n"
DESIGN = "## D-DEMO-1: Designtermbeta\n\nStore chunks in one table.\n"
GRAPH_INDEX = "## Directorycatalog\n\n| D-DEMO-1 | Store | REQ-DEMO-1, REQ-DEMO-9 |\n| D-DEMO-8 | Lost | REQ-DEMO-1 |\n"
CODE = "# implements: REQ-DEMO-1\ndef store_chunks(items):\n    return items\n"
DECISION, REQUIREMENT = "D-DEMO-1", "REQ-DEMO-1"
EDITED_EDGES = {("D-DEMO-1", "REQ-DEMO-1"), ("D-DEMO-1", "REQ-DEMO-7"), ("D-DEMO-2", "REQ-DEMO-2")}
EDITED_INDEX = DESIGN_INDEX.replace("REQ-DEMO-3 to REQ-DEMO-5", "REQ-DEMO-7")
# phuse-fixture: end


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    for rel, data in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
    return repo


def _indexed(tmp_path: Path, files: dict[str, str]) -> Store:
    store = Store(tmp_path / "index.db")
    index_repo(_repo(tmp_path, files), store, HashEmbedder(), full=True)
    return store


def _serves(store: Store) -> set[tuple[str, str]]:
    rows = store.conn.execute("SELECT src, dst, path FROM edges WHERE rel = 'serves'").fetchall()
    assert {path for _, _, path in rows} <= {INDEX}
    return {(src, dst) for src, dst, _ in rows}


def _definition_id(store: Store, title: str) -> int:
    return store.conn.execute("SELECT id FROM chunks WHERE signature LIKE ?", (f"%{title}",)).fetchone()[0]


# tests: REQ-RELATIONSHIPS-9
def test_decision_rows_become_serves_edges(tmp_path: Path):
    store = _indexed(tmp_path, {INDEX: DESIGN_INDEX, "docs/design/other.md": DESIGN_INDEX})
    assert _serves(store) == ROW_EDGES


# tests: REQ-RELATIONSHIPS-6, REQ-RELATIONSHIPS-9
def test_serves_edges_follow_design_index_changes(tmp_path: Path):
    store = Store(tmp_path / "index.db")
    repo = _repo(tmp_path, {INDEX: DESIGN_INDEX})
    index_repo(repo, store, HashEmbedder(), full=True)
    (repo / INDEX).write_text(EDITED_INDEX, encoding="utf-8")
    index_repo(repo, store, HashEmbedder())
    assert _serves(store) == EDITED_EDGES
    (repo / INDEX).unlink()
    index_repo(repo, store, HashEmbedder())
    assert _serves(store) == set()


def _graph(store: Store, out: Path, kind: str = "all") -> tuple[set[tuple[str, str, str]], list]:
    export_graphml(store, out, kind=kind, rels=["serves", "implements"])
    ns = {"g": "http://graphml.graphdrawing.org/xmlns"}
    graph = ET.parse(out)
    edges = {
        (edge.attrib["source"], edge.attrib["target"], edge.findtext("g:data[@key='e_rel']", namespaces=ns))
        for edge in graph.findall(".//g:edge", ns)
    }
    externals = graph.findall(".//g:node/g:data[@key='n_kind'][.='external']", ns)
    return edges, externals


# tests: REQ-RELATIONSHIPS-9, REQ-GRAPHEXPORT-6, REQ-GRAPHEXPORT-7
def test_serves_edges_export_between_definitions(tmp_path: Path):
    store = _indexed(tmp_path, {
        INDEX: GRAPH_INDEX, "docs/spec/demo.md": SPEC, "docs/design/demo.md": DESIGN, "src/b.py": CODE,
    })
    decision = str(_definition_id(store, "Designtermbeta"))
    requirement = str(_definition_id(store, "Spectermalpha"))
    code = str(store.conn.execute("SELECT id FROM chunks WHERE path = 'src/b.py'").fetchone()[0])
    out = tmp_path / "g.graphml"
    assert _graph(store, out) == ({(decision, requirement, "serves"), (code, requirement, "implements")}, [])
    assert _graph(store, out, "spec") == ({(decision, requirement, "serves")}, [])
    assert _graph(store, out, "code") == (set(), [])


# tests: REQ-RELATIONSHIPS-3, REQ-RELATIONSHIPS-9
def test_serves_edges_expand_both_ways(tmp_path: Path):
    store = _indexed(tmp_path, {
        INDEX: GRAPH_INDEX, "docs/spec/demo.md": SPEC, "docs/design/demo.md": DESIGN, "src/b.py": CODE,
    })
    decision = _definition_id(store, "Designtermbeta")
    requirement = _definition_id(store, "Spectermalpha")

    forward, _ = search(store, HashEmbedder(), "Designtermbeta", k=1, correct=False)
    assert forward[0]["id"] == decision
    assert [(r["id"], r["via"]) for r in forward if r["via"]] == [
        (requirement, f"{forward[0]['symbol']} --serves--> {REQUIREMENT}"),
    ]
    reverse, _ = search(store, HashEmbedder(), "Spectermalpha", k=1, correct=False)
    assert reverse[0]["id"] == requirement
    via = {(r["id"], r["via"]) for r in reverse if r["via"]}
    assert (decision, f"{DECISION} --serves--> {reverse[0]['symbol']}") in via
    assert all(r["path"] != INDEX for r in reverse)

    hub, _ = search(store, HashEmbedder(), "Directorycatalog", k=1, correct=False)
    assert hub[0]["path"] == INDEX
    assert not any(r["via"] for r in hub)


# tests: REQ-RELATIONSHIPS-9, REQ-QUERY-6
@pytest.mark.parametrize("kind", ["code", "spec"])
def test_serves_expansion_obeys_kind_filter(tmp_path: Path, kind):
    store = _indexed(tmp_path, {
        INDEX: GRAPH_INDEX, "docs/spec/demo.md": SPEC, "docs/design/demo.md": DESIGN, "src/b.py": CODE,
    })
    results, _ = search(store, HashEmbedder(), "Spectermalpha store_chunks", k=2, correct=False, kind=kind)
    expected = {"section"} if kind == "spec" else {"function"}
    assert {r["kind"] for r in results} == expected
