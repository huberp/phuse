---
slug: INDEXING
---

# phuse — Design: Indexing & Store

Design decisions for the S-INDEXING-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-9: One SQLite file per repo with FTS5

The store is one SQLite file at `~/.cache/phuse/indexes/<sha1(repo-path)[:16]>.db`
with the tables `files`, `chunks`, `embeddings`, `edges`, `chunks_fts` (FTS5,
rowid = chunk.id). BM25 is the strongest single signal on code (exact
identifiers), and FTS5 works without extensions or extra processes
(REQ-INDEXING-5).

## D-PHUSE-24: Incremental maintenance without a watcher

Serves: `REQ-INDEXING-2`, `REQ-INDEXING-3`, `REQ-INDEXING-4`, `REQ-INDEXING-7`
Decision: A repository scan selects files and compares content hashes under canonical repository-relative keys.
Risk: Native path separators can change file identities and Python symbols across platforms.
Constraint: Scan, staleness, chunking, and storage MUST use the same path key.
RejectedAlternatives: Normalize only at output (leaves platform-dependent stored keys and symbols); migrate old keys in place (leaves symbols derived from old keys).

Incrementality comes from the indexer's per-file SHA-256 comparison;
`--full` bypasses it, and a re-index removes files that disappeared together
with their chunks and edges (REQ-INDEXING-2, REQ-INDEXING-3). File selection is
the fixed C/C++ extension set plus `.py` (REQ-INDEXING-6) plus `spec/` and
`docs/` Markdown, minus `.gitignore` entries and excluded directories
(REQ-INDEXING-4). No file
watcher, daemon, or timestamp cache exists; the plain re-scan keeps the CLI
stateless (D-PHUSE-1, D-PHUSE-11).

The indexer keeps native paths for file I/O and converts the relative path
to its POSIX form before comparing keys or passing a path to the chunker.
The next indexing run prunes legacy Windows keys through the normal missing
file path and indexes the affected files under their canonical keys.

## D-PHUSE-28: Referential integrity — three foreign keys, procedural elsewhere

The store enforces the key targets that exist as foreign keys, per connection
via `PRAGMA foreign_keys=ON` (REQ-ROBUSTNESS-2, declarative instead of
procedural-only): `chunks.path → files.path`, `embeddings.chunk_id →
chunks.id`, `chunk_aliases.chunk_id → chunks.id`. No `ON DELETE CASCADE`:
`replace_file` deletes dependents in explicit order inside one transaction
(D-PHUSE-11), and a cascade would hide a broken delete order instead of
failing it. `edges.src/dst` deliberately reference symbols, not chunk rows:
external endpoints have no chunk row (D-PHUSE-21) and symbols are not unique,
so no key target exists; their integrity stays procedural. `chunks_fts`
couples via its rowid binding (D-PHUSE-9); FTS5 declares no foreign keys.
SQLite cannot add a foreign key via `ALTER`: a database opened without the
declared keys is dropped and recreated. The index is derived data; one
`phuse index --full` rebuilds it (D-PHUSE-22).

## Store schema map

Reverse traceability for the store DDL, which stays code-owned in
`src/phuse/store.py` (`SCHEMA`, DWG27). A schema change updates the owning
decision and a row in this map in the same change;
`scripts/check_store.py` enforces the mapping in CI. Only risk-bearing
invariants are listed here (DWG2); column mechanics remain code-owned.
The `SCHEMA` DDL carries the owning decision as an inline comment on every
table and the risk-bearing invariant on the columns that bear it. SQLite
stores the original `CREATE` text verbatim in `sqlite_master.sql`, so
`.schema` (or `SELECT sql FROM sqlite_master`) shows the anchors in every
database, including those built by phuse on other repositories. Comments are
not queryable per column (`PRAGMA table_info` has no comment field); the
comment travels only inside the DDL text.

| Table | Owning decision | Risk-bearing invariant |
| --- | --- | --- |
| `files` | D-PHUSE-24 | the per-file sha256 is the incrementality basis; a re-index prunes disappeared files together with their chunks and edges |
| `chunks` | D-PHUSE-2 | the chunk model (kind, symbol, span, text, embed_text) is the unit every retrieval layer resolves; the symbol is the join handle for edges, aliases, and expansion (REQ-QUERY-3); `path` references `files(path)` (D-PHUSE-28) |
| `embeddings` | D-PHUSE-10 | `chunk_id` is a 1:1 primary key referencing `chunks(id)` (D-PHUSE-28); `vec` is a float32 BLOB with L2-normalized rows, so cosine similarity is a dot product |
| `edges` | D-PHUSE-22 | the `path` column and the `(src, dst, rel, path)` primary key carry per-file replacement; the primary key is the edge-dedup mechanism (D-PHUSE-15) |
| `chunks_fts` | D-PHUSE-9 | the FTS5 rowid equals `chunks.id`; every insert must preserve that binding or FTS hits dangle (REQ-QUERY-1) |
| `vocab` | D-PHUSE-16 | rebuilt from stored chunks only — no embedding recomputation (REQ-CORRECTION-4) |
| `chunk_aliases` | D-PHUSE-18 | the alias fallback fires only when the exact symbol lookup misses (REQ-QUERY-3); `chunk_id` references `chunks(id)` (D-PHUSE-28) |
| `meta` | D-PHUSE-30 | the `embedder` marker names the embedder that produced the stored vectors; a missing marker on a non-empty store reads as `all-MiniLM-L6-v2` (D-PHUSE-31); commands write no vectors before the embedder guard passes (REQ-MODELSELECTION-5) |

## D-PHUSE-53: Store.replace_file contract

Serves: REQ-INDEXING-1, REQ-INDEXING-2, REQ-INDEXING-3
Decision: `Store.replace_file` replaces all rows of one file in one transaction.
Risk: a failure between the delete and the insert leaves a file with no chunks or with chunks and no vectors, and incremental indexing skips it because its hash is current.
Constraint: the indexer MUST treat the call as the only way to write a file's rows.
Contract: pre: `chunks` and `vectors` have equal length and each vector has the embedder dimension; post: the rows of `path` (files, chunks, FTS entries, embeddings, aliases, edges) all come from this call; inv: on any exception the transaction rolls back and the old rows of `path` stay unchanged, and the `embedder` meta key is written at most once.
RejectedAlternatives: per-table writes without a transaction (rejected: a crash leaves partial rows); `ON DELETE CASCADE` (rejected, see D-PHUSE-28).
