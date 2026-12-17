## S-PHUSE-05: Query


### REQ-PHUSE-20: Hybrid retrieval
`phuse q <query>` MUST combine FTS5 BM25 ranking and vector cosine similarity
via Reciprocal Rank Fusion with k=60.

### REQ-PHUSE-21: Output format
`phuse q` MUST print hits as `path:line: symbol [kind] score`. `--json` MUST
return `path`, `line_start`, `symbol`, `kind`, `score`, `via`, and `snippet`
(maximum 400 characters).

### REQ-PHUSE-22: Symbol lookup
`phuse sym <name>` MUST find chunks by exact or substring symbol match.

### REQ-PHUSE-23: Exit codes
phuse MUST exit with 0 on hits or success, 1 without hits, 2 on errors.

### REQ-PHUSE-24: Machine-readable invocation
`--json` output MUST be machine-readable. phuse MUST NOT prompt and MUST NOT
require a TTY.

### REQ-PHUSE-39: Kind filter
`phuse q` MUST accept `--kind code|spec|all` with default `all`. `code` MUST
restrict the results to chunks with kind other than `section`; `spec` MUST
restrict the results to chunks with kind `section`. Expansion results MUST
obey the same restriction.
