"""CLI contract and robustness tests: REQ-QUERY-2/4/5, REQ-EMBEDDINGS-3,
REQ-ROBUSTNESS-1/2.

The CLI runs in a subprocess against an isolated HOME (no model cache, so the
hash-embedder fallback path is exercised) with stdin disabled (no TTY). The
child resolves `phuse` and its dependencies through PYTHONPATH because an
editable install may live under the real HOME's user site-packages.
"""

import json
import os
import re
import site
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from phuse.embedder import HashEmbedder
from phuse.indexer import index_repo
from phuse.store import Store

from test_phuse import CPP, GUIDE_MD

CLI_ENTRY = "import sys; from phuse.cli import main; sys.exit(main())"
REQUIRED_JSON_FIELDS = ("path", "line_start", "symbol", "kind", "score", "via", "snippet")
HIT_LINE_RE = re.compile(r"^\S+:\d+: .+ \[[a-z-]+\] score=\d")


def run_cli(repo: Path, args: list[str], home: Path, timeout: int = 120):
    env = dict(os.environ)
    env.update(HOME=str(home), USERPROFILE=str(home))
    parts = [str(Path(__file__).resolve().parents[1] / "src")]
    user_site = site.getusersitepackages()
    if user_site and Path(user_site).is_dir():
        parts.append(user_site)
    env["PYTHONPATH"] = os.pathsep.join(parts)
    return subprocess.run(
        [sys.executable, "-c", CLI_ENTRY, *args],
        cwd=repo, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, timeout=timeout,
    )


@pytest.fixture()
def cli_repo(tmp_path: Path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "index.cpp").write_bytes(CPP)
    (repo / "docs").mkdir()
    (repo / "docs" / "guide.md").write_text(GUIDE_MD)
    home = tmp_path / "home"
    home.mkdir()
    db = tmp_path / "index.db"
    r = run_cli(repo, ["index", "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 0, r.stderr
    return repo, db, home


# tests: REQ-QUERY-2
def test_q_json_output_contract(cli_repo):
    repo, db, home = cli_repo
    r = run_cli(repo, ["q", "ChunkStore", "--json", "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert data["count"] >= 1
    for hit in data["results"]:
        for field in REQUIRED_JSON_FIELDS:
            assert field in hit, hit
        assert isinstance(hit["snippet"], str)
        assert len(hit["snippet"]) <= 400


# tests: REQ-QUERY-2
def test_q_human_output_format(cli_repo):
    repo, db, home = cli_repo
    r = run_cli(repo, ["q", "ChunkStore", "--no-correct", "--no-expand",
                       "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 0, r.stderr
    hits = [ln for ln in r.stdout.splitlines() if ln.startswith(("src/", "docs/"))]
    assert hits
    for ln in hits:
        assert HIT_LINE_RE.match(ln), ln


# tests: REQ-QUERY-4
def test_exit_code_hit(cli_repo):
    repo, db, home = cli_repo
    r = run_cli(repo, ["sym", "ChunkStore", "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 0, r.stderr
    assert "ChunkStore" in r.stdout


def test_exit_code_no_hits(cli_repo):
    repo, db, home = cli_repo
    r = run_cli(repo, ["sym", "NoSuchSymbolZZZ", "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 1, r.stderr


def test_exit_code_error(cli_repo, tmp_path):
    repo, db, home = cli_repo
    bad_db = tmp_path / "garbage.db"
    bad_db.write_bytes(b"definitely not a sqlite database")
    r = run_cli(repo, ["status", "--db", str(bad_db), "--repo", str(repo)], home)
    assert r.returncode == 2, r.stderr
    assert "error:" in r.stderr


# tests: REQ-QUERY-5
def test_json_machine_readable_without_tty(cli_repo):
    repo, db, home = cli_repo
    r = run_cli(repo, ["q", "semantic index over a codebase", "--json",
                       "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode in (0, 1), r.stderr
    data = json.loads(r.stdout)
    assert set(data) == {"count", "staleness", "corrections", "results"}
    s = run_cli(repo, ["status", "--json", "--db", str(db), "--repo", str(repo)], home)
    assert s.returncode == 0, s.stderr
    json.loads(s.stdout)


# tests: REQ-EMBEDDINGS-3
def test_hash_fallback_warns(cli_repo):
    repo, db, home = cli_repo
    r = run_cli(repo, ["q", "ChunkStore", "--db", str(db), "--repo", str(repo)], home)
    assert "warning: semantic model not found" in r.stderr
    assert r.returncode in (0, 1), r.stderr


# tests: REQ-EMBEDDINGS-3
def test_strict_aborts_without_model(cli_repo):
    repo, db, home = cli_repo
    r = run_cli(repo, ["q", "ChunkStore", "--strict", "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 2, r.stderr
    assert "error: model not downloaded" in r.stderr


# tests: REQ-ROBUSTNESS-1
def test_store_wal_allows_concurrent_reader(tmp_path):
    db = tmp_path / "idx.db"
    s = Store(db)
    try:
        assert s.conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        s.conn.execute("BEGIN IMMEDIATE")
        s.conn.execute("INSERT INTO vocab(word) VALUES ('txprobe')")
        reader = sqlite3.connect(str(db), timeout=5)
        try:
            n = reader.execute("SELECT COUNT(*) FROM vocab").fetchone()[0]
            assert isinstance(n, int)
        finally:
            reader.close()
        s.conn.rollback()
    finally:
        s.close()


class BoomEmbedder:
    dim = HashEmbedder.dim

    def embed_batch(self, texts):
        raise RuntimeError("boom")


# tests: REQ-ROBUSTNESS-2
def test_index_failure_keeps_prior_state(cli_repo):
    repo, db, home = cli_repo
    store = Store(db)
    try:
        before = store.all_file_hashes()
        assert before
        (repo / "src" / "new.cpp").write_bytes(b"void fresh() {}")
        with pytest.raises(RuntimeError):
            index_repo(repo, store, BoomEmbedder(), full=False)
        assert store.all_file_hashes() == before
        assert store.conn.execute(
            "SELECT COUNT(*) FROM chunks WHERE path = 'src/new.cpp'"
        ).fetchone()[0] == 0
    finally:
        store.close()


# tests: REQ-QUERY-7
def test_results_carry_raw_cosine_sim(cli_repo):
    # REQ-QUERY-7: every result carries the raw cosine sim in --json and human output
    repo, db, home = cli_repo
    r = run_cli(repo, ["q", "chunk store", "--db", str(db), "--repo", str(repo), "--json",
                       "--no-correct", "--no-expand"], home)
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    assert data["results"], "expected hits"
    for res in data["results"]:
        assert "sim" in res
        assert -1.0 <= res["sim"] <= 1.0
    r = run_cli(repo, ["q", "chunk store", "--db", str(db), "--repo", str(repo),
                       "--no-correct", "--no-expand"], home)
    assert r.returncode == 0, r.stderr
    assert "sim=" in r.stdout
    assert HIT_LINE_RE.search(r.stdout)


# tests: REQ-QUERY-8
def test_fts_hits_bypass_min_sim(cli_repo):
    # REQ-QUERY-8: an FTS-matched result survives even a threshold above its cosine
    repo, db, home = cli_repo
    r = run_cli(repo, ["q", "ChunkStore", "--db", str(db), "--repo", str(repo),
                       "--min-sim", "0.99", "--no-correct", "--no-expand"], home)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "ChunkStore" in r.stdout


# tests: REQ-QUERY-9
def test_min_sim_filters_noise(cli_repo):
    # REQ-QUERY-9: vector-only noise below the default threshold -> rc 1; --min-sim 0 restores
    repo, db, home = cli_repo
    r = run_cli(repo, ["q", "kuchenrezept", "--db", str(db), "--repo", str(repo),
                       "--no-correct", "--no-expand"], home)
    assert r.returncode == 1, r.stdout
    r = run_cli(repo, ["q", "kuchenrezept", "--db", str(db), "--repo", str(repo),
                       "--min-sim", "0", "--no-correct", "--no-expand"], home)
    assert r.returncode == 0, r.stdout + r.stderr


# tests: REQ-GRAPHEXPORT-17
def test_graph_pca_layout_option(cli_repo, tmp_path):
    repo, db, home = cli_repo
    out = tmp_path / "pca.graphml"
    r = run_cli(repo, ["graph", "--layout", "pca", "--out", str(out),
                       "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'attr.name="x"' in out.read_text()
    assert 'attr.name="y"' in out.read_text()


# tests: REQ-GRAPHCLUSTERING-1
def test_graph_clustering_layout_option(cli_repo, tmp_path):
    repo, db, home = cli_repo
    plain = tmp_path / "plain.graphml"
    out = tmp_path / "clustering.graphml"
    r = run_cli(repo, ["graph", "--out", str(plain),
                       "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'attr.name="phuse_cluster"' not in plain.read_text()
    r = run_cli(repo, ["graph", "--layout", "clustering", "--out", str(out),
                       "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 0, r.stdout + r.stderr
    text = out.read_text()
    assert 'attr.name="phuse_cluster"' in text
    assert 'attr.type="int"' in text
    assert 'attr.name="x"' in text


# tests: REQ-GRAPHSIMILARITY-11
def test_graph_similar_refuses_hash_store(cli_repo, tmp_path):
    repo, db, home = cli_repo
    out = tmp_path / "similar.graphml"
    r = run_cli(repo, ["graph", "--similar", "knn", "--out", str(out),
                       "--db", str(db), "--repo", str(repo)], home)
    assert r.returncode == 2, r.stdout + r.stderr
    assert "hash" in r.stderr
    assert not out.exists()


# tests: REQ-GRAPHSIMILARITY-9, REQ-GRAPHSIMILARITY-10
def test_graph_similar_parameter_errors(cli_repo, tmp_path):
    repo, db, home = cli_repo
    out = tmp_path / "invalid.graphml"
    for options, option_name in (
        (["--similar", "knn", "--sim-k", "0"], "--sim-k"),
        (["--similar", "threshold", "--sim-min", "2"], "--sim-min"),
        (["--sim-k", "3"], "--sim-k"),
        (["--similar", "threshold", "--sim-k", "3"], "--sim-k"),
        (["--similar", "knn", "--sim-min", "0.5"], "--sim-min"),
    ):
        r = run_cli(repo, ["graph", *options, "--out", str(out),
                           "--db", str(db), "--repo", str(repo)], home)
        assert r.returncode == 2, options
        assert option_name in r.stderr, (options, r.stderr)
        assert not out.exists()
