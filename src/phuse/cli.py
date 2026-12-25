"""phuse CLI: index, query, status, setup."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

EXIT_OK = 0
EXIT_NO_HITS = 1
EXIT_ERROR = 2


def default_db_path(repo: Path) -> Path:
    key = hashlib.sha1(str(repo.resolve()).encode()).hexdigest()[:16]
    return Path.home() / ".cache" / "phuse" / "indexes" / f"{key}.db"


def _open_store(args):
    from .store import Store

    repo = Path(args.repo).resolve()
    db = Path(args.db) if getattr(args, "db", None) else default_db_path(repo)
    return Store(db), repo


def _load_embedder(strict: bool):
    from . import embedder

    name = embedder.selected_model()
    if strict and not embedder.model_present(embedder.models_dir(name)):
        print("error: model not downloaded; run `phuse setup` first", file=sys.stderr)
        sys.exit(EXIT_ERROR)
    emb = embedder.load_embedder()
    if isinstance(emb, embedder.HashEmbedder):
        print("warning: semantic model not found, using non-semantic hash embedder"
              " (run `phuse setup`)", file=sys.stderr)
    return emb


# implements: REQ-MODELSELECTION-5, D-PHUSE-30, D-PHUSE-31
def _check_embedder_match(store, emb, full: bool = False) -> bool:
    # no vector read or write before the store's embedder matches the
    # selected one; missing marker on a non-empty store predates the marker and
    # only MiniLM ever wrote it
    if full:
        store.conn.execute("DELETE FROM meta WHERE key = 'embedder'")
        store.conn.commit()
        return True
    marker = store.meta_get("embedder")
    if marker is None:
        counts = store.counts()
        if counts["files"] == 0 and counts["chunks"] == 0:
            return True
        marker = "all-MiniLM-L6-v2"
    active = getattr(emb, "id", None)
    if marker == active:
        return True
    print(f"error: store was built with embedder '{marker}', active embedder is '{active}';"
          f" run `phuse index --full` to rebuild", file=sys.stderr)
    return False


# implements: REQ-ROBUSTNESS-2, D-PHUSE-28
def cmd_index(args) -> int:
    from .indexer import index_repo

    store, repo = _open_store(args)
    try:
        emb = _load_embedder(args.strict)
        if not _check_embedder_match(store, emb, full=args.full):
            return EXIT_ERROR
        if args.full:
            # children before parents: chunks references files, embeddings and
            # chunk_aliases reference chunks
            for table in ("chunks_fts", "chunk_aliases", "embeddings", "chunks", "edges", "files"):
                store.conn.execute(f"DELETE FROM {table}")
            store.conn.commit()

        def progress(path, n_chunks):
            if not args.json:
                print(f"indexed {path} ({n_chunks} chunks)", file=sys.stderr)

        stats = index_repo(repo, store, emb, full=args.full, progress=progress)
        if args.json:
            print(json.dumps(stats, indent=2))
        else:
            print(f"changed={stats['changed']} files={stats['total_files']}"
                  f" chunks={stats['chunks']} edges={stats['edges']}")
        return EXIT_OK
    finally:
        store.close()


# implements: REQ-AGENTTOOL-3, REQ-INDEXING-1, REQ-QUERY-2, REQ-QUERY-6, REQ-QUERY-7
# implements: REQ-RELATIONSHIPS-4, REQ-CORRECTION-5, D-PHUSE-19, D-PHUSE-35
def cmd_query(args) -> int:
    from .indexer import index_repo, staleness_count
    from .query import search

    store, repo = _open_store(args)
    try:
        emb = _load_embedder(args.strict)
        if not _check_embedder_match(store, emb):
            return EXIT_ERROR
        if not args.no_refresh:
            # index-on-read; unchanged files are not re-embedded
            index_repo(repo, store, emb)
        # hash-only walk, also reported alongside no-refresh results
        staleness = staleness_count(repo, store)
        results, corrections = search(store, emb, args.query, k=args.k,
                                      expand=not args.no_expand, correct=not args.no_correct,
                                      kind=args.kind, min_sim=args.min_sim)
        if args.json:
            print(json.dumps({"count": len(results), "staleness": staleness,
                              "corrections": corrections, "results": results}, indent=2))
        else:
            for original, fixed in corrections.items():
                print(f"note: corrected '{original}' -> '{fixed}'")
            for r in results:
                via = f"  via {r['via']}" if r.get("via") else ""
                print(f"{r['path']}:{r['line_start']}: {r['symbol']}"
                      f" [{r['kind']}] score={r['score']} sim={r['sim']}{via}")
        return EXIT_OK if results else EXIT_NO_HITS
    finally:
        store.close()


# implements: REQ-AGENTTOOL-3, REQ-QUERY-3, REQ-MODELSELECTION-5, D-PHUSE-31
def cmd_sym(args) -> int:
    from .indexer import staleness_count

    store, repo = _open_store(args)
    try:
        if not args.no_refresh:
            # refresh before answering; the guard covers the vector write
            from .indexer import index_repo

            emb = _load_embedder(args.strict)
            if not _check_embedder_match(store, emb):
                return EXIT_ERROR
            index_repo(repo, store, emb)
        staleness = staleness_count(repo, store)
        chunks = store.chunks_for_symbol(args.symbol, limit=10)
        if not chunks:
            rows = store.conn.execute(
                "SELECT id FROM chunks WHERE symbol LIKE ? LIMIT 10", (f"%{args.symbol}%",)
            ).fetchall()
            chunks = [store.get_chunk(r[0]) for r in rows]
            chunks = [c for c in chunks if c]
        if args.json:
            for c in chunks:
                c["snippet"] = c.pop("text", "")[:400]
            print(json.dumps({"count": len(chunks), "staleness": staleness,
                              "results": chunks}, indent=2))
        else:
            for c in chunks:
                print(f"{c['path']}:{c['line_start']}: {c['symbol']} [{c['kind']}]")
        return EXIT_OK if chunks else EXIT_NO_HITS
    finally:
        store.close()


# implements: REQ-AGENTTOOL-3, D-PHUSE-35
def cmd_status(args) -> int:
    from .indexer import staleness_count

    store, repo = _open_store(args)
    try:
        stats = store.counts()
        stats["db"] = str(store.db_path)
        stats["repo"] = str(repo)
        # status never embeds; the count is a hash-only walk
        stats["staleness"] = staleness_count(repo, store)
        if args.json:
            print(json.dumps(stats, indent=2))
        else:
            print(f"db={stats['db']} files={stats['files']} chunks={stats['chunks']}"
                  f" edges={stats['edges']} staleness={stats['staleness']}")
        return EXIT_OK
    finally:
        store.close()


# implements: REQ-EMBEDDINGS-2, REQ-MODELSELECTION-3, D-PHUSE-7
def cmd_setup(args) -> int:
    from . import embedder

    if args.model is not None:
        if args.model not in embedder.MODEL_REGISTRY:
            print(f"error: unknown model '{args.model}'; known models: "
                  f"{', '.join(sorted(embedder.MODEL_REGISTRY))}", file=sys.stderr)
            return EXIT_ERROR
        embedder.write_selected_model(args.model)
        d = embedder.download_model(name=args.model)
        print(f"model ready in {d}")
        print(f"selected model: {args.model}")
        return EXIT_OK
    d = embedder.download_model()
    print(f"model ready in {d}")
    return EXIT_OK


# implements: REQ-GRAPHEXPORT-1, REQ-GRAPHCLUSTERING-1, REQ-GRAPHSIMILARITY-1, D-PHUSE-21, D-PHUSE-47, D-PHUSE-62
def cmd_graph(args) -> int:
    from .graph import export_graphml

    store, _ = _open_store(args)
    try:
        rels = [r.strip() for r in args.rel.split(",") if r.strip()] if args.rel else None
        stats = export_graphml(store, Path(args.out), kind=args.kind, rels=rels,
                               layout=args.layout, similar=args.similar,
                               sim_k=args.sim_k, sim_min=args.sim_min)
        if args.json:
            print(json.dumps(stats, indent=2))
        else:
            print(f"wrote {stats['out']} nodes={stats['nodes']} edges={stats['edges']}"
                  f" externals={stats['externals']}")
        return EXIT_OK
    finally:
        store.close()


# implements: REQ-AGENTTOOL-1, D-PHUSE-36
def cmd_mcp(args) -> int:
    # the SDK lives behind the extra; a core install never imports it
    try:
        from .mcp_server import serve
    except ImportError:
        print("error: the MCP server needs the optional extra `phuse[mcp]`;"
              " install with `pip install 'phuse[mcp]'`", file=sys.stderr)
        return EXIT_ERROR
    return serve()


# implements: REQ-QUERY-5, D-PHUSE-14
def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", default=".", help="repository root (default: cwd)")
    common.add_argument("--db", default=None, help="override index database path")
    common.add_argument("--json", action="store_true", help="machine-readable output")
    common.add_argument("--strict", action="store_true", help="fail instead of degrading to hash embedder")
    p = argparse.ArgumentParser(prog="phuse", description="Local-only semantic code search", parents=[common])
    sub = p.add_subparsers(dest="command", required=True)

    p_index = sub.add_parser("index", help="incrementally index the repository", parents=[common])
    p_index.add_argument("--full", action="store_true", help="re-index all files")
    p_index.set_defaults(func=cmd_index)

    p_q = sub.add_parser("q", help="hybrid semantic + full-text search", parents=[common])
    p_q.add_argument("query")
    p_q.add_argument("-k", type=int, default=10)
    p_q.add_argument("--no-expand", action="store_true", help="disable graph expansion")
    p_q.add_argument("--no-correct", action="store_true", help="disable query correction")
    p_q.add_argument("--no-refresh", action="store_true",
                     help="skip the incremental index refresh before answering")
    p_q.add_argument("--min-sim", type=float, default=None,
                     help="minimum raw cosine for vector-only hits (default: embedder-specific)")
    p_q.add_argument("--kind", choices=["code", "spec", "all"], default="all",
                     help="restrict results to code or spec/doc chunks")
    p_q.set_defaults(func=cmd_query)

    p_sym = sub.add_parser("sym", help="exact/fuzzy symbol lookup", parents=[common])
    p_sym.add_argument("symbol")
    p_sym.add_argument("--no-refresh", action="store_true",
                       help="skip the incremental index refresh before answering")
    p_sym.set_defaults(func=cmd_sym)

    p_st = sub.add_parser("status", help="show index statistics", parents=[common])
    p_st.set_defaults(func=cmd_status)

    p_setup = sub.add_parser("setup", help="download the local embedding model (only network use)", parents=[common])
    p_setup.add_argument("--model", default=None, help="download and select a named model (see the registry)")
    p_setup.set_defaults(func=cmd_setup)

    p_mcp = sub.add_parser("mcp", help="run the MCP stdio server (requires the phuse[mcp] extra)",
                           parents=[common])
    p_mcp.set_defaults(func=cmd_mcp)

    p_graph = sub.add_parser("graph", help="export the graph as GraphML (Gephi, yEd, Cytoscape, ...)", parents=[common])
    p_graph.add_argument("--out", default="phuse.graphml", help="output path (default: phuse.graphml)")
    p_graph.add_argument("--kind", choices=["code", "spec", "all"], default="all",
                         help="restrict exported nodes (default: all)")
    p_graph.add_argument("--rel", default=None, help="comma-separated relation filter, e.g. inherits,calls")
    p_graph.add_argument("--layout", choices=["pca", "clustering"], default=None,
                         help="optional PCA coordinates, with phuse_cluster for clustering")
    p_graph.add_argument("--similar", choices=["threshold", "knn", "mutual"], default=None,
                         help="add weighted `similar` edges between chunks by embedding similarity")
    p_graph.add_argument("--sim-k", type=int, default=None,
                         help="neighbours per chunk for knn (default 5) and mutual (default 10)")
    p_graph.add_argument("--sim-min", type=float, default=None,
                         help="minimum cosine for threshold (default 0.7) and mutual (default 0.5)")
    p_graph.set_defaults(func=cmd_graph)
    return p


# implements: REQ-QUERY-4, REQ-SCOPE-1, REQ-SCOPE-3, D-PHUSE-1, D-PHUSE-14
def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
