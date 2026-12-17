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

## Store schema map

Reverse traceability for the store DDL, which stays code-owned in
`src/phuse/store.py` (`SCHEMA`, DWG4.5). A schema change updates the owning
decision and a row in this map in the same change;
`scripts/check_drift.py` enforces the mapping in CI. Only risk-bearing
invariants are listed here (DWG1.2); column mechanics remain code-owned.

| Table | Owning decision | Risk-bearing invariant |
| --- | --- | --- |
| `files` | D-PHUSE-24 | the per-file sha256 is the incrementality basis; a re-index prunes disappeared files together with their chunks and edges |
| `chunks` | D-PHUSE-2 | the chunk model (kind, symbol, span, text, embed_text) is the unit every retrieval layer resolves; the symbol is the join handle for edges, aliases, and expansion (REQ-QUERY-3) |
| `embeddings` | D-PHUSE-10 | `chunk_id` is a 1:1 primary key; `vec` is a float32 BLOB with L2-normalized rows, so cosine similarity is a dot product |
| `edges` | D-PHUSE-22 | the `path` column and the `(src, dst, rel, path)` primary key carry per-file replacement; the primary key is the edge-dedup mechanism (D-PHUSE-15) |
| `chunks_fts` | D-PHUSE-9 | the FTS5 rowid equals `chunks.id`; every insert must preserve that binding or FTS hits dangle (REQ-QUERY-1) |
| `vocab` | D-PHUSE-16 | rebuilt from stored chunks only — no embedding recomputation (REQ-CORRECTION-4) |
| `chunk_aliases` | D-PHUSE-18 | the alias fallback fires only when the exact symbol lookup misses (REQ-QUERY-3) |
