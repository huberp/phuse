---
aspect: QUERY
---

## S-QUERY-1: Query


### REQ-QUERY-1: Hybrid retrieval
`phuse q <query>` MUST combine FTS5 BM25 ranking and vector cosine similarity
via Reciprocal Rank Fusion with k=60.

### REQ-QUERY-2: Output format
`phuse q` MUST print hits as `path:line: symbol [kind] score`. `--json` MUST
return `path`, `line_start`, `symbol`, `kind`, `score`, `via`, and `snippet`
(maximum 400 characters).

### REQ-QUERY-3: Symbol lookup
`phuse sym <name>` MUST find chunks by exact or substring symbol match.

### REQ-QUERY-4: Exit codes
phuse MUST exit with 0 on hits or success, 1 without hits, 2 on errors.

### REQ-QUERY-5: Machine-readable invocation
`--json` output MUST be machine-readable. phuse MUST NOT prompt and MUST NOT
require a TTY.

### REQ-QUERY-6: Kind filter
`phuse q` MUST accept `--kind code|spec|all` with default `all`. `code` MUST
restrict the results to chunks with kind other than `section`; `spec` MUST
restrict the results to chunks with kind `section`. Expansion results MUST
obey the same restriction.

### REQ-QUERY-7: Absolute similarity
Every result MUST carry the raw cosine similarity between the query embedding
and the chunk embedding as a separate `sim` value, in the human output and in
`--json`. `sim` MUST be computed from the L2-normalized vectors and MUST lie
in [-1, 1]. The fused `score` is rank-relative; `sim` is the absolute measure.

### REQ-QUERY-8: Full-text matches bypass the threshold
A result that the full-text branch matched MUST NOT be filtered by the
similarity threshold (REQ-QUERY-9). Symbol and anchor lookups reach phuse
through full-text matching; their semantic cosine is not a relevance signal.

### REQ-QUERY-9: Minimum similarity threshold
A result that only the vector branch matched and whose `sim` (REQ-QUERY-7) is
below the minimum similarity threshold MUST NOT be returned. The threshold
MUST be configurable per invocation via `--min-sim` and MUST be active by
default; the default value MUST be greater than 0 and MUST be documented with
its empirical basis in the design. If no result remains, `phuse q` MUST
report no hits with exit code 1.

### REQ-QUERY-10: Query time budget
A top-10 query against an index of 50,000 chunks MUST return in at most
500 ms. The time is the median wall-clock duration of 3 calls and excludes the
embedder load.
