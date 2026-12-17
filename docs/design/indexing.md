---
slug: INDEXING
---

# phuse — Design: Indexing & Store

Design decisions for the S-INDEXING-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[README.md](README.md).

## D-PHUSE-9: One SQLite file per repo with FTS5

The store is one SQLite file at `~/.cache/phuse/indexes/<sha1(repo-path)[:16]>.db`
with the tables `files`, `chunks`, `embeddings`, `edges`, `chunks_fts` (FTS5,
rowid = chunk.id). BM25 is the strongest single signal on code (exact
identifiers), and FTS5 works without extensions or extra processes
(REQ-INDEXING-5).

## D-PHUSE-24: Incremental maintenance without a watcher

Incrementality comes from the indexer's per-file SHA-256 comparison;
`--full` bypasses it, and a re-index removes files that disappeared together
with their chunks and edges (REQ-INDEXING-2, REQ-INDEXING-3). File selection is
the fixed C/C++ extension set plus `.py` (REQ-INDEXING-6) plus `spec/` and
`docs/` Markdown, minus `.gitignore` entries and excluded directories
(REQ-INDEXING-4). No file
watcher, daemon, or timestamp cache exists; the plain re-scan keeps the CLI
stateless (D-PHUSE-1, D-PHUSE-11).
