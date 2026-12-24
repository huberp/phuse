---
slug: QUERY
---

# phuse — Design: Query & Ranking

Design decisions for the S-QUERY-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-10: Vectors as float32 BLOBs with NumPy brute force

Brute-force cosine over in-memory vectors is sufficient below 50k chunks
(< 10 ms) and avoids a native extension dependency in the prototype. The
production path is `sqlite-vec` (drop-in for the `embeddings` table) or HNSW
beyond ~100k chunks (REQ-QUERY-1).

## D-PHUSE-12: Hybrid retrieval via Reciprocal Rank Fusion

The FTS5 ranking (BM25) and the vector ranking (cosine) are combined via RRF
with k=60. RRF is robust against the scale difference of the two signals and
needs no tuning (REQ-QUERY-1).

## D-PHUSE-59: Full-text query construction

Serves: `REQ-QUERY-1`, `REQ-QUERY-8`
Decision: The full-text branch matches each word token of the query as a quoted FTS5 prefix term and joins the terms with `OR`.
Risk: Query text passed as FTS5 syntax raises syntax errors on quotes and brackets, and treats `AND`, `OR`, `NOT`, `NEAR` and `column:` as operators the user did not intend; an empty full-text ranking also removes the REQ-QUERY-8 bypass for symbol and anchor lookups.
Constraint: `Store.search_fts` MUST NOT pass query text to `MATCH` as FTS5 syntax; every word token MUST reach `MATCH` as a quoted prefix term.
RejectedAlternatives: Raw FTS5 syntax (syntax errors and unintended operators); `AND` join (one word absent from the index empties the ranking); exact terms without prefix (`serial` misses `serialization`); phrase and boolean operators for the user (the query input targets natural language and identifiers, and the vector ranking covers word order).

A word token is a run of word characters; quotes, brackets, colons and other
punctuation separate tokens and never reach `MATCH`. BM25 ranks a chunk that
matches more terms higher, so the `OR` join widens recall without flattening
the ranking. A query without a word token yields an empty full-text ranking,
and a `MATCH` error yields an empty full-text ranking instead of a failed
query. Query correction (D-PHUSE-16) runs before construction, so a corrected
query reaches `MATCH` with the corrected tokens.

Example: `NOT "ring buffer` becomes `"NOT"* OR "ring"* OR "buffer"*`.

## D-PHUSE-14: CLI contract

Exit codes 0/1/2, `--json` with stable fields, no prompts. This is the future
hook/MCP contract: a wrapper passes through the same machine output without
changing the CLI. `phuse setup` is the only network path and skips existing
files (REQ-QUERY-2 to REQ-QUERY-5).

## D-PHUSE-19: Unified ranking with kind filter

Code and prose chunks compete in one RRF ranking; `--kind code|spec|all`
(default `all`) filters the fused list before the top-k cut and applies to
expansion results as well. Filtering after fusion keeps one contract and one
score scale; the `kind` field makes provenance visible. A separate index or
per-kind weighting would duplicate machinery without answering any query that
the filter cannot (REQ-QUERY-6).

## D-PHUSE-32: Raw cosine `sim` alongside the rank-relative fused score

The displayed `score` is rank-relative: RRF output normalized by the top hit,
so rank 1 always shows 1.0 and the number carries no absolute meaning. Every
result therefore additionally carries `sim`, the raw cosine between the query
embedding and the chunk embedding. Both vectors are L2-normalized (D-PHUSE-10),
so the dot product is the cosine and `sim` lies in [-1, 1] (REQ-QUERY-7).
`sim` is computed at fusion time for every candidate with a vector rank.
Expanded neighbors carry their own raw cosine and are not thresholded: they
attach to a parent hit that already passed the filter (D-PHUSE-33), and a
second threshold on the expansion would silently shrink the graph view.
Risk: reading `score` as an absolute similarity — the kuchenrezept finding.
The two fields stay separate; `score` ranks, `sim` qualifies. Implementation
latitude: display rounding.

## D-PHUSE-33: Model-specific minimum similarity, uniform including hash

Vector-only results below the minimum similarity threshold are dropped from
the fused list before the top-k cut, mirroring the `--kind` filter position
(D-PHUSE-19). Results matched by the FTS branch are exempt (REQ-QUERY-8):
the bypass set is the set of chunk ids the FTS ranking contributed to the
fusion. Symbol and anchor lookups reach phuse through FTS; their semantic
cosine is not a relevance signal.

The default threshold is model-specific and lives in the model registry
(D-PHUSE-29): `all-MiniLM-L6-v2` 0.30, `bge-small-en-v1.5` 0.55, hash 0.20.
Empirical basis, measured on this repository (412 chunks, top-10 raw cosine):
MiniLM relevant 0.42-0.73 vs irrelevant 0.14-0.16; bge relevant 0.65-0.83 vs
irrelevant 0.48-0.54; hash relevant 0.23-0.54 vs irrelevant 0.07-0.18. The
threshold applies uniformly to every embedder including the degraded hash
mode: collision noise (kuchenrezept: sim 0.07) falls below the threshold and
yields no hits with exit code 1 (REQ-QUERY-9); useful hash results survive
through the FTS bypass. `--min-sim <value>` overrides per invocation;
`--min-sim 0` disables the filter.

Risk: the values are tied to the model and its parameters. Adding a model to
the registry, or changing a model's parameters (query prefix, context length,
quantization), shifts the cosine distribution and requires re-tuning the
`min_sim` value of the affected entry; the registry is the single place that
pairs a model with its threshold, and an entry without a measured `min_sim`
is incomplete. The kuchenrezept case re-tunes nothing: it is noise by
construction (REQ-QUERY-7, D-PHUSE-32).
