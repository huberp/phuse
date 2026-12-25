from pathlib import Path

import pytest

from phuse.chunker import chunk_source
from phuse.embedder import HashEmbedder
from phuse.indexer import index_repo
from phuse.prose import chunk_markdown
from phuse.query import search
from phuse.store import Store

CPP = b"""
namespace phu {

/// Stores chunks in SQLite.
class ChunkStore {
public:
    void put(const Chunk& c);
};

/** Semantic index over a codebase. */
class SemanticIndex : public ChunkStore {
public:
    void insert(const std::string& path) {
        ChunkStore store;
        store.put(Chunk{});
    }
};

enum class Mode { Fast, Exact };

#define PHU_MAX 64

class Rendezvous {
public:
    void arm(bool ready);
    bool resumeAtBlockStart();
};

class LaneEngine : public SemanticIndex {
public:
    void onBlock() {
        rendezvous_.arm(true);
        if (rendezvous_.resumeAtBlockStart()) {
            reset();
        }
    }
private:
    Rendezvous rendezvous_;
};

}
"""


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    src = tmp_path / "src"
    src.mkdir()
    (src / "index.cpp").write_bytes(CPP)
    (tmp_path / ".gitignore").write_text("build/\n")
    (tmp_path / "build" / "gen.cpp").parent.mkdir()
    (tmp_path / "build" / "gen.cpp").write_bytes(b"void generated() {}")
    (tmp_path / "spec").mkdir()
    (tmp_path / "spec" / "state.md").write_text(SPEC_MD)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text(GUIDE_MD)
    (tmp_path / "README.md").write_text("# Root\n\nnot indexed\n")
    return tmp_path


# phuse-fixture: begin
SPEC_MD = """# Lane State Management

Top intro text with the REQ-LANES-03 anchor and the scope anchor S-LANES-01.

## Serialization

The serializer writes one ValueTree per lane as specified in REQ-LANES-09 of the spec.
The lane tree layout matches the child that the state serializer writes per
lane, including clamping and default handling for missing or invalid fields.

### Versioning

Versioning migrates old presets. See D-LANES-14 for the decision.

## Tiny

short.
"""

GUIDE_MD = """# User Guide

Install the plugin by copying the VST3 bundle into your plugin folder.
"""

ANCHOR_MD = """# Guide

## S-GUIDE-1: Setup
Short.

### REQ-GUIDE-1: Install
Run the installer.

## Notes
See REQ-GUIDE-1 for details.

## Tiny
short.
"""


@pytest.fixture()
def store(repo: Path) -> Store:
    s = Store(tmp_db(repo))
    index_repo(repo, s, HashEmbedder(), full=True)
    return s


def tmp_db(repo: Path) -> Path:
    return repo.parent / "index.db"


# tests: REQ-CHUNKING-1
def test_chunker_extracts_symbols():
    result = chunk_source("index.cpp", CPP)
    symbols = {c.symbol for c in result.chunks}
    assert "phu::ChunkStore" in symbols
    assert "phu::SemanticIndex::insert" in symbols
    kinds = {c.kind for c in result.chunks}
    assert "class" in kinds
    assert "method" in kinds


# tests: REQ-CHUNKING-2
def test_chunker_attaches_doc_comments():
    result = chunk_source("index.cpp", CPP)
    by_symbol = {c.symbol: c for c in result.chunks}
    assert "Semantic index over a codebase." in by_symbol["phu::SemanticIndex"].doc_comment
    assert "Stores chunks in SQLite." in by_symbol["phu::ChunkStore"].doc_comment


# tests: REQ-RELATIONSHIPS-1
def test_chunker_edges():
    result = chunk_source("index.cpp", CPP)
    rels = {(e[0], e[2]) for e in result.edges}
    assert ("phu::SemanticIndex", "inherits") in rels
    assert ("phu::SemanticIndex::insert", "calls") in rels


# tests: REQ-INDEXING-4
def test_index_skips_gitignore_and_build(repo: Path, store: Store):
    paths = {p for (p,) in store.conn.execute("SELECT path FROM files")}
    assert "src/index.cpp" in paths
    assert not any(p.startswith("build/") for p in paths)


# tests: REQ-INDEXING-1
def test_incremental_index_only_changes_changed_files(repo: Path, store: Store):
    before = store.counts()
    stats = index_repo(repo, store, HashEmbedder())
    assert stats["changed"] == 0
    assert store.counts() == before

    (repo / "src" / "index.cpp").write_bytes(CPP + b"\nvoid extra() {}\n")
    stats = index_repo(repo, store, HashEmbedder())
    assert stats["changed"] == 1


# tests: REQ-RELATIONSHIPS-4, REQ-QUERY-1
def test_hybrid_search_finds_relevant_symbol(store: Store):
    results, corrections = search(store, HashEmbedder(), "semantic index insert", k=5, expand=False)
    assert corrections == {}
    assert results
    assert any("SemanticIndex" in r["symbol"] for r in results)


# tests: REQ-QUERY-1
def test_fts_find_macro(store: Store):
    results, _ = search(store, HashEmbedder(), "PHU_MAX", k=5, expand=False)
    assert results
    assert "PHU_MAX" in results[0]["snippet"] or any(
        "PHU_MAX" in r["snippet"] for r in results
    )


# tests: REQ-QUERY-1
@pytest.mark.parametrize("query", ["Rendez", 'NOT "Rendezvous AND (', "missingword OR Rendezvous"])
def test_fts_terms_are_or_joined_prefixes_not_syntax(store: Store, query: str):
    rendezvous = {
        cid for (cid,) in store.conn.execute("SELECT id FROM chunks WHERE symbol LIKE '%Rendezvous'")
    }
    hits = {cid for cid, _ in store.search_fts(query, 20)}
    assert rendezvous & hits


# tests: REQ-CORRECTION-1, REQ-CORRECTION-3
def test_query_correction_fixes_typo(store: Store):
    results, corrections = search(store, HashEmbedder(), "what is rendevouzes doing", k=5, expand=False)
    assert corrections == {"rendevouzes": "rendezvous"}
    assert any("Rendezvous" in r["symbol"] or "rendezvous" in r["snippet"] for r in results)
    assert all(r["corrections"] == corrections for r in results)


# tests: REQ-CORRECTION-1
def test_no_correction_for_known_token(store: Store):
    _, corrections = search(store, HashEmbedder(), "SemanticIndex insert", k=5, expand=False)
    assert corrections == {}


# tests: REQ-CORRECTION-2
def test_correction_respects_distance_limit(store: Store):
    _, corrections = search(store, HashEmbedder(), "XyzzyIndex", k=5, expand=False)
    assert corrections == {}


# tests: REQ-CORRECTION-1
def test_natural_word_not_corrected(store: Store):
    _, corrections = search(store, HashEmbedder(), "what are the most important concepts", k=5, expand=False)
    assert corrections == {}


# tests: REQ-CORRECTION-5
def test_correction_opt_out(store: Store):
    results, corrections = search(store, HashEmbedder(), "what is rendevouzes doing",
                                  k=5, expand=False, correct=False)
    assert corrections == {}
    assert all(r["corrections"] == {} for r in results)


# tests: REQ-RELATIONSHIPS-3
def test_graph_expansion_adds_related_class(store: Store):
    results, _ = search(store, HashEmbedder(), "semantic index insert", k=3, expand=True)
    symbols = {r["symbol"] for r in results}
    via = [r["via"] for r in results if r.get("via")]
    assert "phu::ChunkStore" in symbols or any("ChunkStore" in v for v in via)


# tests: REQ-QUERY-3
def test_sym_lookup(store: Store):
    chunks = store.chunks_for_symbol("phu::SemanticIndex::insert")
    assert len(chunks) == 1
    assert chunks[0]["path"] == "src/index.cpp"


# tests: REQ-PROSE-1
def test_markdown_scope(store: Store):
    paths = {p for (p,) in store.conn.execute("SELECT path FROM files")}
    assert "spec/state.md" in paths
    assert "docs/guide.md" in paths
    assert "README.md" not in paths


# tests: REQ-PROSE-2
def test_prose_chunking():
    result = chunk_markdown("spec/state.md", SPEC_MD)
    symbols = {c.symbol for c in result.chunks}
    assert "Lane State Management" in symbols
    assert "Lane State Management :: Serialization" in symbols
    assert not any(s.endswith(":: Tiny") for s in symbols)
    ser = next(c for c in result.chunks if c.symbol == "Lane State Management :: Serialization")
    assert "Versioning" in ser.text
    assert ser.context == ["Lane State Management"]
    for chunk in result.chunks:
        assert len(chunk.context) == len(set(chunk.context)), chunk.symbol


# phuse-fixture: begin
# tests: REQ-PROSE-2
def test_anchor_heading_sections_stand_alone():
    result = chunk_markdown("docs/guide.md", ANCHOR_MD)
    symbols = {c.symbol for c in result.chunks}
    assert "Guide :: S-GUIDE-1: Setup" in symbols
    assert "Guide :: S-GUIDE-1: Setup :: REQ-GUIDE-1: Install" in symbols
    assert not any(s.endswith(":: Notes") or s.endswith(":: Tiny") for s in symbols)
    req = next(c for c in result.chunks if c.symbol.endswith("REQ-GUIDE-1: Install"))
    assert "REQ-GUIDE-1" in req.aliases
    root = next(c for c in result.chunks if c.symbol == "Guide")
    assert "See REQ-GUIDE-1 for details." in root.text


# tests: REQ-PROSE-3
def test_anchor_aliases(store: Store):
    for anchor in ("S-LANES-01", "REQ-LANES-03", "REQ-LANES-09", "D-LANES-14"):
        chunks = store.chunks_for_symbol(anchor, limit=10)
        assert len(chunks) == 1, anchor
        assert chunks[0]["path"] == "spec/state.md", anchor
        assert anchor in chunks[0]["text"], anchor


# tests: REQ-PROSE-3
def test_legacy_short_form_produces_no_alias():
    result = chunk_markdown("spec/legacy.md", "See D-14 and D-LANES-14 for details.\n")
    aliases = {a for c in result.chunks for a in c.aliases}
    assert "D-LANES-14" in aliases
    assert "D-14" not in aliases


# tests: REQ-PROSE-3
def test_prose_aliases_occur_in_chunk_text():
    result = chunk_markdown("spec/state.md", SPEC_MD)
    for c in result.chunks:
        for alias in c.aliases:
            assert alias in c.text, (c.symbol, alias)


# tests: REQ-PROSE-3
def test_prose_aliases_exclude_emitted_child_sections():
    result = chunk_markdown("spec/state.md", SPEC_MD)
    root = next(c for c in result.chunks if c.symbol == "Lane State Management")
    ser = next(c for c in result.chunks
               if c.symbol == "Lane State Management :: Serialization")
    assert {"REQ-LANES-03", "S-LANES-01"} <= set(root.aliases)
    assert "REQ-LANES-09" not in root.aliases
    assert "D-LANES-14" not in root.aliases
    assert {"REQ-LANES-09", "D-LANES-14"} <= set(ser.aliases)


# phuse-fixture: end


# tests: REQ-RELATIONSHIPS-5
def test_contains_edges(store: Store):
    edges = store.conn.execute("SELECT src, dst FROM edges WHERE rel = 'contains'").fetchall()
    assert ("Lane State Management", "Lane State Management :: Serialization") in edges


# tests: REQ-QUERY-6
def test_kind_filter(store: Store):
    # min_sim=0 isolates REQ-QUERY-6: the hash-collision hits this test relies on
    # sit below the default threshold (REQ-QUERY-9) and are covered there
    r_code, _ = search(store, HashEmbedder(), "serialization", k=20, kind="code", min_sim=0)
    r_spec, _ = search(store, HashEmbedder(), "serialization", k=20, kind="spec", min_sim=0)
    r_all, _ = search(store, HashEmbedder(), "serialization", k=20, kind="all", min_sim=0)
    assert r_code and all(r["kind"] != "section" for r in r_code)
    assert r_spec and all(r["kind"] == "section" for r in r_spec)
    assert any(r["kind"] == "section" for r in r_all)


GRAPHML_NS = "{http://graphml.graphdrawing.org/xmlns}"


def _insert_layout_chunk(store: Store, chunk_id: int, symbol: str, path: str,
                         vector, kind: str = "function"):
    import numpy as np

    store.conn.execute(
        "INSERT OR IGNORE INTO files(path, sha256, indexed_at) VALUES (?, '-', '-')",
        (path,),
    )
    store.conn.execute(
        "INSERT INTO chunks(id, path, line_start, line_end, kind, symbol, context,"
        " signature, doc_comment, text, embed_text) VALUES (?, ?, 1, 1, ?, ?, '[]', ?, '', '', '')",
        (chunk_id, path, kind, symbol, symbol),
    )
    if vector is not None:
        store.conn.execute(
            "INSERT INTO embeddings(chunk_id, vec) VALUES (?, ?)",
            (chunk_id, np.asarray(vector, dtype=np.float32).tobytes()),
        )


@pytest.fixture()
def layout_store(tmp_path: Path) -> Store:
    store = Store(tmp_path / "layout.db")
    for chunk in (
        (1, "a", "a.cpp", [1, 0], "function"),
        (2, "b", "a.cpp", [0, 2], "function"),
        (3, "c", "b.cpp", [-1, 0], "function"),
        (4, "d", "b.cpp", [0, -2], "section"),
    ):
        _insert_layout_chunk(store, *chunk)
    store.conn.executemany(
        "INSERT INTO edges(src, dst, rel, path) VALUES (?, ?, ?, ?)",
        [
            ("a", "ExternalType", "uses", "a.cpp"),
            ("b", "ExternalType", "uses", "a.cpp"),
            ("ExternalA", "ExternalB", "uses", "a.cpp"),
            ("ExternalB", "ExternalC", "uses", "a.cpp"),
        ],
    )
    store.conn.commit()
    return store


def _graphml_nodes(path: Path) -> dict[str, dict[str, str]]:
    import xml.etree.ElementTree as ET

    root = ET.parse(path).getroot()
    return {
        node.get("id"): {
            data.get("key"): data.text
            for data in node.findall(f"{GRAPHML_NS}data")
        }
        for node in root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}node")
    }


def _coordinates(nodes: dict[str, dict[str, str]], node_id: str):
    return float(nodes[node_id]["n_x"]), float(nodes[node_id]["n_y"])


# tests: REQ-GRAPHEXPORT-17, REQ-GRAPHEXPORT-19, REQ-GRAPHEXPORT-20, REQ-GRAPHEXPORT-21, REQ-GRAPHEXPORT-22, REQ-GRAPHEXPORT-23, REQ-GRAPHEXPORT-24, REQ-GRAPHEXPORT-25
def test_graphml_pca_layout_coordinates_and_centroids(tmp_path: Path, layout_store: Store):
    import xml.etree.ElementTree as ET

    from phuse.graph import export_graphml

    plain = tmp_path / "plain.graphml"
    export_graphml(layout_store, plain)
    assert all("n_x" not in data and "n_y" not in data
               for data in _graphml_nodes(plain).values())

    out = tmp_path / "pca.graphml"
    export_graphml(layout_store, out, layout="pca")
    root = ET.parse(out).getroot()
    keys = {key.get("id"): key for key in root.findall(f"{GRAPHML_NS}key")}
    assert keys["n_x"].get("attr.name") == "x"
    assert keys["n_x"].get("attr.type") == "double"
    assert keys["n_y"].get("attr.name") == "y"
    nodes = _graphml_nodes(out)
    assert all("n_x" in data and "n_y" in data for data in nodes.values())
    expected = {
        "1": (0, 1),
        "2": (2, 0),
        "3": (0, -1),
        "4": (-2, 0),
        "file::a.cpp": (1, 0.5),
        "file::b.cpp": (-1, -0.5),
        "ext::ExternalType": (1, 0.5),
    }
    for node_id, coordinate in expected.items():
        assert _coordinates(nodes, node_id) == pytest.approx(coordinate)


# tests: REQ-GRAPHEXPORT-26, REQ-GRAPHEXPORT-28
def test_graphml_pca_layout_fallback_is_deterministic(tmp_path: Path, layout_store: Store):
    from phuse.graph import export_graphml

    first = tmp_path / "first.graphml"
    second = tmp_path / "second.graphml"
    export_graphml(layout_store, first, layout="pca")
    export_graphml(layout_store, second, layout="pca")
    first_nodes = _graphml_nodes(first)
    second_nodes = _graphml_nodes(second)
    assert first_nodes == second_nodes
    expected = {
        "ext::ExternalA": (-2, -1),
        "ext::ExternalB": (2, -1),
        "ext::ExternalC": (-2, 1),
    }
    for node_id, coordinate in expected.items():
        assert _coordinates(first_nodes, node_id) == pytest.approx(coordinate)


# tests: REQ-GRAPHEXPORT-18
def test_graphml_pca_fit_ignores_kind_filter(tmp_path: Path, layout_store: Store):
    from phuse.graph import export_graphml

    full = tmp_path / "full.graphml"
    spec = tmp_path / "spec.graphml"
    filtered = tmp_path / "filtered.graphml"
    export_graphml(layout_store, full, layout="pca")
    export_graphml(layout_store, spec, kind="spec", layout="pca")
    export_graphml(layout_store, filtered, kind="spec", rels=["contains"], layout="pca")
    expected = _coordinates(_graphml_nodes(full), "4")
    assert _coordinates(_graphml_nodes(spec), "4") == pytest.approx(expected)
    assert _coordinates(_graphml_nodes(filtered), "4") == pytest.approx(expected)


# tests: REQ-GRAPHEXPORT-27
def test_graphml_pca_degenerate_input_uses_grid(tmp_path: Path):
    from phuse.graph import export_graphml

    store = Store(tmp_path / "degenerate.db")
    _insert_layout_chunk(store, 1, "only", "a.cpp", [1, 0])
    store.conn.commit()
    out = tmp_path / "degenerate.graphml"
    export_graphml(store, out, layout="pca")
    nodes = _graphml_nodes(out)
    assert _coordinates(nodes, "1") == pytest.approx((0, 0))
    assert _coordinates(nodes, "file::a.cpp") == pytest.approx((1, 0))


# tests: REQ-GRAPHEXPORT-29, REQ-GRAPHEXPORT-30
def test_graphml_pca_layout_has_no_side_effects(tmp_path: Path, store: Store):
    from phuse.graph import export_graphml

    before_dump = list(store.conn.iterdump())
    before_results, before_corrections = search(
        store, HashEmbedder(), "serialization", k=20, min_sim=0)
    export_graphml(store, tmp_path / "pca.graphml", layout="pca")
    after_results, after_corrections = search(
        store, HashEmbedder(), "serialization", k=20, min_sim=0)
    assert list(store.conn.iterdump()) == before_dump
    assert after_results == before_results
    assert after_corrections == before_corrections


CLUSTERING_ANGLES = [91.753, 100.233, 109.092, 160.227, 181.637, 199.259,
                     223.985, 285.358, 356.026, 358.38]


def _clustering_vectors():
    import math

    return [[math.cos(math.radians(angle)), math.sin(math.radians(angle))]
            for angle in CLUSTERING_ANGLES]


def _expected_cluster_labels(method):
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import pdist

    distances = pdist(_clustering_vectors(), metric="cosine")
    return fcluster(linkage(distances, method=method), t=6,
                    criterion="maxclust").tolist()


@pytest.fixture()
def clustering_store(tmp_path: Path) -> Store:
    store = Store(tmp_path / "clustering.db")
    for index, vector in enumerate(_clustering_vectors(), start=1):
        kind = "function" if index <= 5 else "section"
        path = "a.cpp" if index <= 5 else "b.cpp"
        _insert_layout_chunk(store, index, f"sym{index}", path, vector, kind)
    store.conn.commit()
    return store


# tests: REQ-GRAPHCLUSTERING-3
def test_graphml_clustering_distances_are_unique_pairs(layout_store: Store):
    from phuse.graph import _condensed_cosine_distances, _embedding_rows

    rows = _embedding_rows(layout_store)
    distances = _condensed_cosine_distances(rows)
    # vectors [1, 0], [0, 2], [-1, 0], [0, -2]: exactly one cosine distance
    # per pair i < j in row-major order, without diagonal or duplicates
    assert len(distances) == 4 * 3 // 2
    assert distances.tolist() == pytest.approx([1.0, 2.0, 1.0, 1.0, 2.0, 1.0])


# tests: REQ-GRAPHCLUSTERING-4, REQ-GRAPHCLUSTERING-5
def test_graphml_clustering_average_linkage_cut(clustering_store: Store):
    from phuse.graph import _cluster_ids

    expected = _expected_cluster_labels("average")
    # fixture sensitivity: the maxclust cut distinguishes average linkage
    # from single and complete linkage
    assert expected != _expected_cluster_labels("single")
    assert expected != _expected_cluster_labels("complete")
    assert len(set(expected)) <= 6
    assert _cluster_ids(clustering_store) == {
        index: int(label) for index, label in enumerate(expected, start=1)}


# tests: REQ-GRAPHCLUSTERING-1, REQ-GRAPHCLUSTERING-5, REQ-GRAPHCLUSTERING-6, REQ-GRAPHCLUSTERING-7, REQ-GRAPHCLUSTERING-8, REQ-GRAPHCLUSTERING-9
def test_graphml_clustering_layout_attributes(tmp_path: Path, layout_store: Store):
    import xml.etree.ElementTree as ET

    from phuse.graph import export_graphml

    plain = tmp_path / "plain.graphml"
    export_graphml(layout_store, plain)
    assert all("n_cluster" not in data for data in _graphml_nodes(plain).values())

    out = tmp_path / "clustering.graphml"
    export_graphml(layout_store, out, layout="clustering")
    root = ET.parse(out).getroot()
    keys = {key.get("id"): key for key in root.findall(f"{GRAPHML_NS}key")}
    assert keys["n_cluster"].get("attr.name") == "phuse_cluster"
    assert keys["n_cluster"].get("attr.type") == "int"
    nodes = _graphml_nodes(out)
    assert all("n_cluster" in data for data in nodes.values())
    chunk_values = [int(nodes[str(cid)]["n_cluster"]) for cid in (1, 2, 3, 4)]
    assert all(value >= 1 for value in chunk_values)
    assert len(set(chunk_values)) <= 6
    for node_id, data in nodes.items():
        if not node_id.isdigit():
            assert data["n_cluster"] == "0"


# tests: REQ-GRAPHCLUSTERING-2
def test_graphml_clustering_fit_ignores_kind_filter(tmp_path: Path,
                                                    clustering_store: Store):
    from phuse.graph import export_graphml

    full = tmp_path / "full.graphml"
    spec = tmp_path / "spec.graphml"
    export_graphml(clustering_store, full, layout="clustering")
    export_graphml(clustering_store, spec, kind="spec", layout="clustering")
    full_nodes = _graphml_nodes(full)
    spec_nodes = _graphml_nodes(spec)
    for cid in range(6, 11):
        assert str(cid) in spec_nodes
        assert spec_nodes[str(cid)]["n_cluster"] == full_nodes[str(cid)]["n_cluster"]


# tests: REQ-GRAPHCLUSTERING-10
def test_graphml_clustering_coordinates_match_pca(tmp_path: Path, layout_store: Store):
    from phuse.graph import export_graphml

    pca = tmp_path / "pca.graphml"
    clustering = tmp_path / "clustering.graphml"
    export_graphml(layout_store, pca, layout="pca")
    export_graphml(layout_store, clustering, layout="clustering")
    pca_nodes = _graphml_nodes(pca)
    clustering_nodes = _graphml_nodes(clustering)
    assert set(pca_nodes) == set(clustering_nodes)
    for node_id, data in clustering_nodes.items():
        assert "n_x" in data and "n_y" in data
        assert _coordinates(clustering_nodes, node_id) == pytest.approx(
            _coordinates(pca_nodes, node_id))


# tests: REQ-GRAPHCLUSTERING-11
def test_graphml_clustering_degenerate_input(tmp_path: Path):
    from phuse.graph import export_graphml

    store = Store(tmp_path / "degenerate.db")
    _insert_layout_chunk(store, 1, "only", "a.cpp", [1, 0])
    store.conn.commit()
    out = tmp_path / "degenerate.graphml"
    export_graphml(store, out, layout="clustering")
    nodes = _graphml_nodes(out)
    assert nodes["1"]["n_cluster"] == "0"
    assert _coordinates(nodes, "1") == pytest.approx((0, 0))
    assert _coordinates(nodes, "file::a.cpp") == pytest.approx((1, 0))


# tests: REQ-GRAPHCLUSTERING-12
def test_graphml_clustering_reproducible(tmp_path: Path, clustering_store: Store):
    from phuse.graph import export_graphml

    first = tmp_path / "first.graphml"
    second = tmp_path / "second.graphml"
    export_graphml(clustering_store, first, layout="clustering")
    export_graphml(clustering_store, second, layout="clustering")
    assert _graphml_nodes(first) == _graphml_nodes(second)


# tests: REQ-GRAPHCLUSTERING-13, REQ-GRAPHCLUSTERING-14
def test_graphml_clustering_no_side_effects(tmp_path: Path, store: Store):
    from phuse.graph import export_graphml

    before_dump = list(store.conn.iterdump())
    before_results, before_corrections = search(
        store, HashEmbedder(), "serialization", k=20, min_sim=0)
    export_graphml(store, tmp_path / "clustering.graphml", layout="clustering")
    after_results, after_corrections = search(
        store, HashEmbedder(), "serialization", k=20, min_sim=0)
    assert list(store.conn.iterdump()) == before_dump
    assert after_results == before_results
    assert after_corrections == before_corrections


# Pair similarities of the fixture vectors: (1,2) 0.8, (1,3) 0.6, (2,3) 0.96,
# (2,5) -0.6, (3,5) -0.8; every pair with chunk 4 and the pair (1,5) is 0.
SIMILARITY_CHUNKS = (
    (1, "a", "a.cpp", [1, 0, 0], "function"),
    (2, "b", "a.cpp", [0.8, 0.6, 0], "function"),
    (3, "c", "b.md", [0.6, 0.8, 0], "section"),
    (4, "d", "b.md", [0, 0, 1], "section"),
    (5, "e", "c.cpp", [0, -1, 0], "function"),
)


@pytest.fixture()
def similarity_store(tmp_path: Path) -> Store:
    store = Store(tmp_path / "similarity.db")
    for chunk in SIMILARITY_CHUNKS:
        _insert_layout_chunk(store, *chunk)
    store.conn.execute(
        "INSERT INTO edges(src, dst, rel, path) VALUES ('a', 'd', 'uses', 'a.cpp')")
    store.conn.commit()
    return store


def _weighted_edges(path: Path) -> list[tuple[str, str, str, float]]:
    import xml.etree.ElementTree as ET

    result = []
    for edge in ET.parse(path).getroot().findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}edge"):
        data = {d.get("key"): d.text for d in edge.findall(f"{GRAPHML_NS}data")}
        result.append((edge.get("source"), edge.get("target"), data["e_rel"],
                       float(data["e_weight"])))
    return result


def _similar_edges(path: Path) -> dict[tuple[int, int], float]:
    return {(int(source), int(target)): weight
            for source, target, rel, weight in _weighted_edges(path) if rel == "similar"}


# tests: REQ-GRAPHSIMILARITY-1, REQ-GRAPHSIMILARITY-3, REQ-GRAPHSIMILARITY-4, REQ-GRAPHSIMILARITY-8, REQ-GRAPHSIMILARITY-12, REQ-GRAPHSIMILARITY-15, REQ-GRAPHEXPORT-32
def test_graphml_similarity_threshold(tmp_path: Path, similarity_store: Store):
    from phuse.graph import export_graphml

    plain = tmp_path / "plain.graphml"
    export_graphml(similarity_store, plain)
    assert _similar_edges(plain) == {}

    out = tmp_path / "threshold.graphml"
    stats = export_graphml(similarity_store, out, similar="threshold")
    edges = _weighted_edges(out)
    assert stats["edges"] == len(edges)
    assert _similar_edges(out) == pytest.approx({(1, 2): 0.8, (2, 3): 0.96})
    assert len([edge for edge in edges if edge[2] == "similar"]) == 2
    assert all(weight == 1.0 for _, _, rel, weight in edges if rel != "similar")

    lower = tmp_path / "lower.graphml"
    export_graphml(similarity_store, lower, similar="threshold", sim_min=0.5)
    assert _similar_edges(lower) == pytest.approx({(1, 2): 0.8, (1, 3): 0.6, (2, 3): 0.96})


# tests: REQ-GRAPHSIMILARITY-5, REQ-GRAPHSIMILARITY-6, REQ-GRAPHSIMILARITY-8
def test_graphml_similarity_knn_tie_break(tmp_path: Path, similarity_store: Store):
    from phuse.graph import export_graphml

    one = tmp_path / "one.graphml"
    export_graphml(similarity_store, one, similar="knn", sim_k=1)
    # chunk 4 ties at 0 with 1, 2, 3, 5 and chunk 5 ties at 0 with 1 and 4:
    # the lower chunk id wins both ties
    assert set(_similar_edges(one)) == {(1, 2), (2, 3), (1, 4), (1, 5)}

    two = tmp_path / "two.graphml"
    export_graphml(similarity_store, two, similar="knn", sim_k=2)
    assert set(_similar_edges(two)) == {(1, 2), (1, 3), (2, 3), (1, 4), (2, 4),
                                        (1, 5), (4, 5)}

    default = tmp_path / "default.graphml"
    export_graphml(similarity_store, default, similar="knn")
    assert len(_similar_edges(default)) == 5 * 4 // 2


# tests: REQ-GRAPHSIMILARITY-7, REQ-GRAPHSIMILARITY-8
def test_graphml_similarity_mutual(tmp_path: Path, similarity_store: Store):
    from phuse.graph import export_graphml

    cases = (
        ({"sim_k": 1}, {(2, 3)}),
        ({"sim_k": 2}, {(1, 2), (1, 3), (2, 3)}),
        ({"sim_k": 2, "sim_min": 0.7}, {(1, 2), (2, 3)}),
        ({}, {(1, 2), (1, 3), (2, 3)}),
        ({"sim_min": -1}, {(i, j) for i in range(1, 6) for j in range(i + 1, 6)}),
    )
    for index, (options, expected) in enumerate(cases):
        out = tmp_path / f"mutual{index}.graphml"
        export_graphml(similarity_store, out, similar="mutual", **options)
        assert set(_similar_edges(out)) == expected, options


# tests: REQ-GRAPHSIMILARITY-2, REQ-GRAPHSIMILARITY-13
def test_graphml_similarity_input_ignores_kind_filter(tmp_path: Path,
                                                      similarity_store: Store):
    from phuse.graph import export_graphml

    mutual = tmp_path / "mutual.graphml"
    # over all chunks the only mutual pair for k=1 is (2, 3); over the code
    # chunks alone (1, 2) would be mutual
    export_graphml(similarity_store, mutual, kind="code", similar="mutual", sim_k=1)
    assert _similar_edges(mutual) == {}

    threshold = tmp_path / "threshold.graphml"
    export_graphml(similarity_store, threshold, kind="code", similar="threshold", sim_min=0.5)
    assert set(_similar_edges(threshold)) == {(1, 2)}


# tests: REQ-GRAPHSIMILARITY-14
def test_graphml_similarity_rel_filter(tmp_path: Path, similarity_store: Store):
    from phuse.graph import export_graphml

    uses = tmp_path / "uses.graphml"
    export_graphml(similarity_store, uses, rels=["uses"], similar="threshold")
    assert {edge[2] for edge in _weighted_edges(uses)} == {"uses"}

    similar = tmp_path / "similar.graphml"
    export_graphml(similarity_store, similar, rels=["similar"], similar="threshold")
    assert {edge[2] for edge in _weighted_edges(similar)} == {"similar"}


# tests: REQ-GRAPHSIMILARITY-9, REQ-GRAPHSIMILARITY-10
def test_graphml_similarity_parameter_validation(tmp_path: Path, similarity_store: Store):
    from phuse.graph import export_graphml

    out = tmp_path / "invalid.graphml"
    for options in (
        {"similar": "knn", "sim_k": 0},
        {"similar": "mutual", "sim_k": -3},
        {"similar": "threshold", "sim_min": 1.5},
        {"similar": "mutual", "sim_min": -1.01},
        {"sim_k": 3},
        {"sim_min": 0.5},
        {"similar": "threshold", "sim_k": 3},
        {"similar": "knn", "sim_min": 0.5},
        {"similar": "nearest"},
    ):
        with pytest.raises(ValueError):
            export_graphml(similarity_store, out, **options)
        assert not out.exists(), options
    export_graphml(similarity_store, out, similar="threshold", sim_min=-1)
    export_graphml(similarity_store, out, similar="mutual", sim_k=1, sim_min=1)


# tests: REQ-GRAPHSIMILARITY-11
def test_graphml_similarity_refuses_hash_store(tmp_path: Path, similarity_store: Store):
    from phuse.graph import export_graphml

    similarity_store.meta_set("embedder", "hash")
    out = tmp_path / "hash.graphml"
    with pytest.raises(ValueError, match="hash"):
        export_graphml(similarity_store, out, similar="knn")
    assert not out.exists()
    export_graphml(similarity_store, out)
    assert out.exists()


# tests: REQ-GRAPHSIMILARITY-16
def test_graphml_similarity_keeps_layout(tmp_path: Path, similarity_store: Store):
    from phuse.graph import export_graphml

    for layout in ("pca", "clustering"):
        plain = tmp_path / f"{layout}.graphml"
        similar = tmp_path / f"{layout}-similar.graphml"
        export_graphml(similarity_store, plain, layout=layout)
        export_graphml(similarity_store, similar, layout=layout, similar="knn", sim_k=2)
        assert _similar_edges(similar)
        assert _graphml_nodes(similar) == _graphml_nodes(plain)


# tests: REQ-GRAPHSIMILARITY-17
def test_graphml_similarity_reproducible(tmp_path: Path, similarity_store: Store):
    from phuse.graph import export_graphml

    first = tmp_path / "first.graphml"
    second = tmp_path / "second.graphml"
    export_graphml(similarity_store, first, similar="mutual", sim_k=2)
    export_graphml(similarity_store, second, similar="mutual", sim_k=2)
    assert first.read_bytes() == second.read_bytes()


# tests: REQ-GRAPHSIMILARITY-18, REQ-GRAPHSIMILARITY-19
def test_graphml_similarity_no_side_effects(tmp_path: Path, store: Store):
    from phuse.graph import export_graphml

    # a missing marker reads as MiniLM, which admits similarity export on the
    # hash-built fixture
    store.conn.execute("DELETE FROM meta WHERE key = 'embedder'")
    store.conn.commit()
    before_dump = list(store.conn.iterdump())
    before_results, before_corrections = search(
        store, HashEmbedder(), "serialization", k=20, min_sim=0)
    export_graphml(store, tmp_path / "similar.graphml", similar="knn")
    after_results, after_corrections = search(
        store, HashEmbedder(), "serialization", k=20, min_sim=0)
    assert _similar_edges(tmp_path / "similar.graphml")
    assert list(store.conn.iterdump()) == before_dump
    assert after_results == before_results
    assert after_corrections == before_corrections
    assert not store.conn.execute("SELECT 1 FROM edges WHERE rel = 'similar'").fetchone()


# tests: REQ-GRAPHEXPORT-1, REQ-GRAPHEXPORT-2, REQ-GRAPHEXPORT-13, REQ-GRAPHEXPORT-14, REQ-GRAPHEXPORT-31, REQ-GRAPHEXPORT-32
def test_graphml_export(tmp_path: Path, store: Store):
    import xml.etree.ElementTree as ET

    out = tmp_path / "g.graphml"
    from phuse.graph import export_graphml
    stats = export_graphml(store, out)
    assert stats["externals"] > 0
    root = ET.parse(out).getroot()
    assert root.tag == f"{GRAPHML_NS}graphml"
    nodes = root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}node")
    edges = root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}edge")
    node_data = {
        node.get("id"): {d.get("key"): d.text for d in node.findall(f"{GRAPHML_NS}data")}
        for node in nodes
    }
    file_nodes = {node_id: data for node_id, data in node_data.items() if data["n_kind"] == "file"}
    expected_paths = {path for (path,) in store.conn.execute("SELECT DISTINCT path FROM chunks")}
    assert {data["n_path"] for data in file_nodes.values()} == expected_paths
    assert set(file_nodes) == {f"file::{path}" for path in expected_paths}
    for data in file_nodes.values():
        assert data["n_label"] == data["n_path"]
        assert data["n_line"] == "0"
    chunk_paths = dict(store.conn.execute("SELECT id, path FROM chunks"))
    chunk_of = {}
    for edge in edges:
        rel = next(d.text for d in edge.findall(f"{GRAPHML_NS}data") if d.get("key") == "e_rel")
        if rel == "chunk-of":
            chunk_of[edge.get("source")] = edge.get("target")
    assert chunk_of == {str(cid): f"file::{path}" for cid, path in chunk_paths.items()}
    assert stats["nodes"] == len(nodes)
    assert stats["nodes"] == store.counts()["chunks"] + len(file_nodes) + stats["externals"]
    assert len(edges) == stats["edges"]
    data = node_data[next(iter({str(cid) for cid in chunk_paths}))]
    assert set(data) == {"n_label", "n_kind", "n_path", "n_line"}
    keys = {key.get("id"): key for key in root.findall(f"{GRAPHML_NS}key")}
    assert keys["e_weight"].get("attr.name") == "weight"
    assert keys["e_weight"].get("attr.type") == "double"
    assert keys["e_weight"].get("for") == "edge"
    for edge in edges:
        edge_data = {d.get("key"): d.text for d in edge.findall(f"{GRAPHML_NS}data")}
        assert set(edge_data) == {"e_rel", "e_weight"}
        assert float(edge_data["e_weight"]) == 1.0


# tests: REQ-GRAPHEXPORT-3, REQ-GRAPHEXPORT-4, REQ-GRAPHEXPORT-5, REQ-GRAPHEXPORT-13, REQ-GRAPHEXPORT-14
def test_graphml_filters(tmp_path: Path, store: Store):
    import xml.etree.ElementTree as ET

    from phuse.graph import export_graphml
    spec_out = tmp_path / "spec.graphml"
    export_graphml(store, spec_out, kind="spec")
    spec_root = ET.parse(spec_out).getroot()
    kinds = {d.text for n in spec_root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}node")
             for d in n.findall(f"{GRAPHML_NS}data") if d.get("key") == "n_kind"}
    assert kinds == {"section", "file"}
    expected_paths = {path for (path,) in store.conn.execute(
        "SELECT DISTINCT path FROM chunks WHERE kind = 'section'")}
    spec_file_paths = {d.text for n in spec_root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}node")
                       for d in n.findall(f"{GRAPHML_NS}data")
                       if d.get("key") == "n_path" and n.find(
                           f"{GRAPHML_NS}data[@key='n_kind']").text == "file"}
    assert spec_file_paths == expected_paths

    rel_out = tmp_path / "rel.graphml"
    export_graphml(store, rel_out, kind="spec", rels=["contains"])
    rel_root = ET.parse(rel_out).getroot()
    rel_file_paths = {d.text for n in rel_root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}node")
                      for d in n.findall(f"{GRAPHML_NS}data")
                      if d.get("key") == "n_path" and n.find(
                          f"{GRAPHML_NS}data[@key='n_kind']").text == "file"}
    assert rel_file_paths == expected_paths
    for e in rel_root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}edge"):
        rel = next(d for d in e.findall(f"{GRAPHML_NS}data") if d.get("key") == "e_rel")
        assert rel.text == "contains"


# tests: REQ-GRAPHEXPORT-15, REQ-GRAPHEXPORT-16
def test_graphml_file_graph_has_no_side_effects(tmp_path: Path, store: Store):
    from phuse.graph import export_graphml

    before_dump = list(store.conn.iterdump())
    before_results, before_corrections = search(
        store, HashEmbedder(), "serialization", k=20, min_sim=0)
    export_graphml(store, tmp_path / "g.graphml")
    after_results, after_corrections = search(
        store, HashEmbedder(), "serialization", k=20, min_sim=0)
    assert list(store.conn.iterdump()) == before_dump
    assert after_results == before_results
    assert after_corrections == before_corrections
    assert not store.conn.execute("SELECT 1 FROM edges WHERE rel = 'chunk-of'").fetchone()


# tests: REQ-GRAPHEXPORT-3, REQ-GRAPHEXPORT-8, REQ-GRAPHEXPORT-9
def test_graphml_external_nodes(tmp_path: Path, store: Store):
    import xml.etree.ElementTree as ET

    from phuse.graph import export_graphml
    out = tmp_path / "ext.graphml"
    stats = export_graphml(store, out)
    assert stats["externals"] > 0
    root = ET.parse(out).getroot()
    nodes = root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}node")
    kinds = {}
    for n in nodes:
        d = {x.get("key"): x.text for x in n.findall(f"{GRAPHML_NS}data")}
        kinds[n.get("id")] = d["n_kind"]
    ext_ids = [nid for nid, k in kinds.items() if k == "external"]
    assert ext_ids and all(nid.startswith("ext::") for nid in ext_ids)
    labels = set()
    for e in root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}edge"):
        for end in (e.get("source"), e.get("target")):
            assert end in kinds
        if e.get("source").startswith("ext::") or e.get("target").startswith("ext::"):
            rel = next(d for d in e.findall(f"{GRAPHML_NS}data") if d.get("key") == "e_rel")
            assert rel != "calls"
    for n in nodes:
        d = {x.get("key"): x.text for x in n.findall(f"{GRAPHML_NS}data")}
        if d["n_kind"] == "external":
            labels.add(d["n_label"])
    assert "put" not in labels


def _graphml_edges(path: Path) -> set[tuple[str, str, str]]:
    import xml.etree.ElementTree as ET

    root = ET.parse(path).getroot()
    return {
        (e.get("source"), e.get("target"),
         next(d.text for d in e.findall(f"{GRAPHML_NS}data") if d.get("key") == "e_rel"))
        for e in root.findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}edge")
    }


@pytest.fixture()
def resolution_store(tmp_path: Path) -> Store:
    store = Store(tmp_path / "resolution.db")
    _insert_layout_chunk(store, 1, "dup", "a.cpp", None)
    _insert_layout_chunk(store, 2, "dup", "b.cpp", None)
    _insert_layout_chunk(store, 3, "user", "a.cpp", None)
    _insert_layout_chunk(store, 4, "Spec", "s.md", None, kind="section")
    store.conn.executemany(
        "INSERT INTO edges(src, dst, rel, path) VALUES (?, ?, ?, ?)",
        [
            ("user", "dup", "uses", "a.cpp"),
            ("user", "Spec", "uses", "a.cpp"),
            ("user", "Orphan", "uses", "a.cpp"),
            ("Unused", "Unused2", "has-a", "a.cpp"),
        ],
    )
    store.conn.commit()
    return store


# tests: REQ-GRAPHEXPORT-6
def test_graphml_endpoint_resolution_lowest_id(tmp_path: Path, resolution_store: Store):
    from phuse.graph import export_graphml

    out = tmp_path / "r.graphml"
    export_graphml(resolution_store, out)
    edges = _graphml_edges(out)
    assert ("3", "1", "uses") in edges
    assert ("3", "2", "uses") not in edges


# tests: REQ-GRAPHEXPORT-7
def test_graphml_kind_filter_drops_excluded_chunk_edges(tmp_path: Path, resolution_store: Store):
    from phuse.graph import export_graphml

    out = tmp_path / "k.graphml"
    export_graphml(resolution_store, out, kind="code")
    assert ("3", "4", "uses") not in _graphml_edges(out)
    assert "4" not in _graphml_nodes(out)
    export_graphml(resolution_store, out, kind="all")
    assert ("3", "4", "uses") in _graphml_edges(out)


# tests: REQ-GRAPHEXPORT-11, REQ-GRAPHEXPORT-12
def test_graphml_external_node_attributes_and_references(tmp_path: Path, resolution_store: Store):
    from phuse.graph import export_graphml

    out = tmp_path / "e.graphml"
    export_graphml(resolution_store, out)
    nodes = _graphml_nodes(out)
    external = nodes["ext::Orphan"]
    assert (external["n_label"], external["n_kind"], external["n_path"] or "", external["n_line"]) == (
        "Orphan", "external", "", "0")
    export_graphml(resolution_store, out, rels=["calls"])
    assert not [n for n in _graphml_nodes(out) if n.startswith("ext::")]
    export_graphml(resolution_store, out, rels=["has-a"])
    assert {n for n in _graphml_nodes(out) if n.startswith("ext::")} == {"ext::Unused", "ext::Unused2"}
    export_graphml(resolution_store, out, rels=["uses"])
    assert "ext::Unused" not in _graphml_nodes(out)


# tests: REQ-GRAPHEXPORT-3, REQ-GRAPHEXPORT-10
def test_graphml_spec_kind_has_no_externals(tmp_path: Path, store: Store):
    import xml.etree.ElementTree as ET

    from phuse.graph import export_graphml
    out = tmp_path / "spec.graphml"
    stats = export_graphml(store, out, kind="spec")
    assert stats["externals"] == 0
    kinds = {d.text for n in ET.parse(out).getroot().findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}node")
             for d in n.findall(f"{GRAPHML_NS}data") if d.get("key") == "n_kind"}
    assert "external" not in kinds


# tests: REQ-RELATIONSHIPS-6, REQ-RELATIONSHIPS-2
def test_edges_follow_file_changes(tmp_path: Path):
    from phuse.indexer import index_repo
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "index.cpp").write_bytes(CPP)
    db = Store(tmp_path / "index.db")
    index_repo(repo, db, HashEmbedder(), full=True)
    (repo / "src" / "index.cpp").write_bytes(
        CPP.replace(b"class LaneEngine : public SemanticIndex {", b"class LaneEngine {")
    )
    index_repo(repo, db, HashEmbedder())
    edges = {(src, dst, rel) for src, dst, rel in
             db.conn.execute("SELECT src, dst, rel FROM edges")}
    assert not any(src == "phu::LaneEngine" and rel == "inherits"
                   for src, dst, rel in edges)
    assert any(src == "phu::LaneEngine" and dst == "phu::Rendezvous" and rel == "has-a"
               for src, dst, rel in edges)


# tests: REQ-GRAPHEXPORT-3, REQ-GRAPHEXPORT-10
def test_kind_filter_drops_unresolved_endpoints(tmp_path: Path, store: Store):
    import xml.etree.ElementTree as ET

    from phuse.graph import export_graphml
    store.conn.execute(
        "INSERT INTO edges(src, dst, rel, path) VALUES ('someFreeFn', 'phu::Rendezvous', 'uses', 'x.cpp')"
    )
    store.conn.commit()
    out = tmp_path / "spec.graphml"
    stats = export_graphml(store, out, kind="spec")
    assert stats["externals"] == 0
    kinds = {d.text for n in ET.parse(out).getroot().findall(f"{GRAPHML_NS}graph/{GRAPHML_NS}node")
             for d in n.findall(f"{GRAPHML_NS}data") if d.get("key") == "n_kind"}
    assert "external" not in kinds
    full = tmp_path / "full.graphml"
    stats_full = export_graphml(store, full)
    assert stats_full["externals"] > 0


# tests: REQ-CHUNKING-7, REQ-RELATIONSHIPS-2
def test_qualified_out_of_line_symbols():
    from phuse.chunker import chunk_source
    src = b"""
namespace phu {

class Widget {
public:
    Widget();
    ~Widget();
    void refresh();
    bool operator==(const Widget& other) const;
    int inClass() { return 1; }
private:
    int state_;
};

class Base {};
class Derived : public Base {};

Widget::Widget() : state_(0) {}
Widget::~Widget() {}
void Widget::refresh() { state_ = 1; }
bool Widget::operator==(const Widget& other) const { return state_ == other.state_; }

}
"""
    result = chunk_source("src/widget.cpp", src)
    kinds = {c.symbol: c.kind for c in result.chunks}
    assert kinds["phu::Widget"] == "class"
    assert kinds["phu::Widget::Widget"] == "function"
    assert kinds["phu::Widget::~Widget"] == "function"
    assert kinds["phu::Widget::refresh"] == "function"
    assert kinds["phu::Widget::operator=="] == "function"
    assert kinds["phu::Widget::inClass"] == "method"
    assert kinds["phu::Derived"] == "class"
    types = {"class", "struct", "enum"}
    impls = {"function", "method", "function-part"}
    pairs = [(c.symbol, c.kind) for c in result.chunks]
    for a, ka in pairs:
        for b, kb in pairs:
            assert not (a == b and ka in types and kb in impls), \
                f"symbol collision: {a} ({ka}/{kb})"
    rels = {(e[0], e[1], e[2]) for e in result.edges}
    assert ("phu::Derived", "Base", "inherits") in rels
    assert ("phu::Widget", "Widget", "has-a") in rels


# tests: REQ-CHUNKING-3
def test_embed_text_order():
    result = chunk_source("index.cpp", CPP)
    chunk = next(c for c in result.chunks if c.symbol == "phu::SemanticIndex")
    text = chunk.embed_text
    markers = [
        m
        for m in (
            chunk.doc_comment,
            " :: ".join(chunk.context),
            chunk.symbol,
            chunk.signature,
        )
        if m
    ]
    positions = [text.index(m) for m in markers]
    assert positions == sorted(positions)
    assert text.endswith(chunk.text)


def _large_function_source() -> bytes:
    lines = [b"namespace phu {", b"void big() {"]
    for i in range(220):
        lines.append(f"    int variable_{i} = {i};".encode())
    lines += [b"}", b"}"]
    return b"\n".join(lines) + b"\n"


# tests: REQ-CHUNKING-4
def test_large_function_split_into_numbered_parts():
    result = chunk_source("big.cpp", _large_function_source())
    parts = [c for c in result.chunks if c.symbol.startswith("phu::big#")]
    assert len(parts) > 1
    n = len(parts)
    for i, chunk in enumerate(parts, 1):
        assert chunk.symbol == f"phu::big#{i}/{n}"
        assert chunk.kind == "function-part"
    combined = "\n".join(c.text for c in parts)
    assert "variable_0 =" in combined
    assert "variable_219 =" in combined


# tests: REQ-CHUNKING-5
def test_small_declarations_merge_into_preamble():
    result = chunk_source("index.cpp", CPP)
    preambles = [c for c in result.chunks if c.kind == "preamble"]
    assert len(preambles) == 1
    assert preambles[0].symbol == "index.cpp#preamble"
    assert "#define" in preambles[0].text


# tests: REQ-CHUNKING-6
def test_parse_error_falls_back_to_line_windows(repo, store):
    broken = b"namespace phu {\nclass Broken {\n" + b"    void f( {\n" * 50 + b"}\n"
    (repo / "src" / "broken.cpp").write_bytes(broken)
    index_repo(repo, store, HashEmbedder())
    kinds = {k for (k,) in store.conn.execute(
        "SELECT kind FROM chunks WHERE path = 'src/broken.cpp'"
    )}
    assert "window" in kinds


# tests: REQ-CORRECTION-4
def test_vocabulary_contains_identifier_parts(store):
    vocab = store.vocabulary()
    assert "rendezvous" in vocab
    assert "semantic" in vocab
    assert "index" in vocab


# tests: REQ-CORRECTION-4
def test_rebuild_vocab_keeps_embeddings(store):
    before = store.conn.execute(
        "SELECT chunk_id, vec FROM embeddings ORDER BY chunk_id"
    ).fetchall()
    count = store.rebuild_vocab()
    after = store.conn.execute(
        "SELECT chunk_id, vec FROM embeddings ORDER BY chunk_id"
    ).fetchall()
    assert count > 0
    assert before == after


# tests: REQ-INDEXING-5
def test_default_db_path(isolated_home):
    import hashlib

    from phuse.cli import default_db_path

    repo = isolated_home / "repo"
    path = default_db_path(repo)
    key = hashlib.sha1(str(repo.resolve()).encode()).hexdigest()[:16]
    assert path == isolated_home / ".cache" / "phuse" / "indexes" / f"{key}.db"


# tests: REQ-SCOPE-2
def test_repository_contains_all_artifacts():
    root = Path(__file__).resolve().parent.parent
    for rel in (
        "docs/spec/Spec-Index.md",
        "docs/spec/scope.md",
        "docs/spec/indexing.md",
        "docs/spec/chunking.md",
        "docs/spec/prose.md",
        "docs/spec/relationships.md",
        "docs/spec/query.md",
        "docs/spec/correction.md",
        "docs/spec/embeddings.md",
        "docs/spec/robustness.md",
        "docs/spec/graph-export.md",
        "docs/design/Design-Index.md",
        "docs/design/scope.md",
        "docs/design/indexing.md",
        "docs/design/chunking.md",
        "docs/design/prose.md",
        "docs/design/relationships.md",
        "docs/design/query.md",
        "docs/design/correction.md",
        "docs/design/embeddings.md",
        "docs/design/robustness.md",
        "docs/design/graph-export.md",
        "docs/test-matrix.md",
        "src/phuse/__init__.py",
        "tests/test_phuse.py",
        "pyproject.toml",
    ):
        assert (root / rel).is_file(), rel


# tests: REQ-SCOPE-3
def test_library_modules_import_without_cli():
    import importlib

    for name in (
        "phuse.store",
        "phuse.indexer",
        "phuse.query",
        "phuse.chunker",
        "phuse.embedder",
        "phuse.prose",
        "phuse.graph",
    ):
        assert importlib.import_module(name) is not None


def test_chunk_markdown_strips_frontmatter():
    source = "---\naspect: PROSE\n---\n\n# Title\n\nBody text.\n"
    result = chunk_markdown("spec/x.md", source)
    text = "\n".join(c.text for c in result.chunks)
    assert "aspect" not in text
    assert "---" not in text
    assert any("Body text." in c.text for c in result.chunks)


def test_chunk_markdown_strips_crlf_frontmatter():
    # the indexer decodes raw bytes, so CRLF text reaches chunk_markdown unnormalized
    source = "---\r\naspect: PROSE\r\n---\r\n\r\n# Title\r\n\r\nBody text.\r\n"
    result = chunk_markdown("spec/x.md", source)
    text = "\n".join(c.text for c in result.chunks)
    assert "aspect" not in text
    assert "---" not in text
    assert any("Body text." in c.text for c in result.chunks)


def test_expansion_via_reports_stored_direction(store: Store):
    # upward expansion: the ranked child pulls the parent; via must show the
    # stored parent -> child edge, not an inverted arrow
    results, _ = search(store, HashEmbedder(), "serialization", k=5, expand=True)
    pulled = next(r for r in results if r["symbol"] == "Lane State Management")
    assert pulled["via"] == (
        "Lane State Management --contains--> Lane State Management :: Serialization"
    )


def test_store_declares_foreign_keys(tmp_path):
    # REQ-ROBUSTNESS-2: the schema must declare the key targets that exist
    s = Store(tmp_path / "x.db")
    expected = {"chunks": "files", "embeddings": "chunks", "chunk_aliases": "chunks"}
    for table, parent in expected.items():
        parents = {row[2] for row in s.conn.execute(f"PRAGMA foreign_key_list({table})")}
        assert parent in parents, table


def test_foreign_keys_enforced(tmp_path):
    # REQ-ROBUSTNESS-2: an orphan embedding must be rejected, not silently stored
    import sqlite3

    s = Store(tmp_path / "x.db")
    with pytest.raises(sqlite3.IntegrityError):
        s.conn.execute("INSERT INTO embeddings(chunk_id, vec) VALUES (999, X'00')")
    s.conn.rollback()


def test_legacy_store_without_foreign_keys_is_rebuilt(tmp_path):
    # D-PHUSE-28: a database created before the FK decision cannot gain FKs via
    # ALTER; the store must drop and recreate it so REQ-ROBUSTNESS-2 is enforced
    import sqlite3

    db = tmp_path / "x.db"
    legacy = sqlite3.connect(db)
    legacy.executescript(
        "CREATE TABLE files(path TEXT PRIMARY KEY, sha256 TEXT NOT NULL, indexed_at TEXT NOT NULL);"
        "CREATE TABLE chunks(id INTEGER PRIMARY KEY, path TEXT NOT NULL, line_start INTEGER NOT NULL,"
        " line_end INTEGER NOT NULL, kind TEXT NOT NULL, symbol TEXT NOT NULL, context TEXT NOT NULL,"
        " signature TEXT NOT NULL, doc_comment TEXT NOT NULL DEFAULT '', text TEXT NOT NULL,"
        " embed_text TEXT NOT NULL);"
        "INSERT INTO files VALUES ('a.cpp', 'sha', '2024-01-01');"
    )
    legacy.commit()
    legacy.close()
    s = Store(db)
    assert s.conn.execute("PRAGMA foreign_key_list(chunks)").fetchall()
    assert s.conn.execute("SELECT COUNT(*) FROM files").fetchone()[0] == 0


# tests: REQ-RELATIONSHIPS-2
def test_ambiguous_edge_target_keeps_raw_text(tmp_path: Path):
    source = b"""
namespace audio { class Lane {}; }
namespace ui { class Lane {}; }
namespace audio { class Mixer { Lane lane_; }; }
class Solo { audio::Lane lane_; };
class Cold { ::ui::Lane lane_; };
"""
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "m.cpp").write_bytes(source)
    db = Store(tmp_path / "index.db")
    index_repo(repo, db, HashEmbedder(), full=True)
    edges = set(db.conn.execute("SELECT src, dst FROM edges WHERE rel = 'has-a'"))
    assert ("audio::Mixer", "Lane") in edges
    assert not any(dst in ("audio::Lane", "ui::Lane") for src, dst in edges
                   if src == "audio::Mixer")
    assert ("Solo", "audio::Lane") in edges
    assert ("Solo", "ui::Lane") not in edges
    assert ("Cold", "ui::Lane") in edges
