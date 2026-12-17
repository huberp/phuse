# phuse — Design: Query & Ranking

Design decisions for the S-PHUSE-05 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[README.md](README.md).

## D-PHUSE-10: Vectors as float32 BLOBs with NumPy brute force

Brute-force cosine over in-memory vectors is sufficient below 50k chunks
(< 10 ms) and avoids a native extension dependency in the prototype. The
production path is `sqlite-vec` (drop-in for the `embeddings` table) or HNSW
beyond ~100k chunks (REQ-PHUSE-20).

## D-PHUSE-12: Hybrid retrieval via Reciprocal Rank Fusion

The FTS5 ranking (BM25) and the vector ranking (cosine) are combined via RRF
with k=60. RRF is robust against the scale difference of the two signals and
needs no tuning (REQ-PHUSE-20).

## D-PHUSE-14: CLI contract

Exit codes 0/1/2, `--json` with stable fields, no prompts. This is the future
hook/MCP contract: a wrapper passes through the same machine output without
changing the CLI. `phuse setup` is the only network path and skips existing
files (REQ-PHUSE-21 to REQ-PHUSE-24).

## D-PHUSE-19: Unified ranking with kind filter

Code and prose chunks compete in one RRF ranking; `--kind code|spec|all`
(default `all`) filters the fused list before the top-k cut and applies to
expansion results as well. Filtering after fusion keeps one contract and one
score scale; the `kind` field makes provenance visible. A separate index or
per-kind weighting would duplicate machinery without answering any query that
the filter cannot (REQ-PHUSE-39).
