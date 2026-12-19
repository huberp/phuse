---
slug: MODELSELECTION
---

# phuse — Design: Model Selection

Design decisions for the S-MODELSELECTION-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-29: Model registry with per-model query prefix

A static registry in the embedder module maps a model name to its tokenizer
file, its quantized ONNX file, its vector dimension, and an optional query
prefix. Both registry entries (`all-MiniLM-L6-v2`, `bge-small-en-v1.5`) are
384 dimensions, so the store dimension stays unchanged
(REQ-MODELSELECTION-1). `phuse setup --model <name>` resolves through this
registry; an unknown name fails with exit code 2 and lists the known names
(REQ-MODELSELECTION-3). The bge entry carries the model card's retrieval
instruction `Represent this sentence for searching relevant passages: ` as
its query prefix. The prefix prepends to the query embedding only; chunk
embeddings stay unprefixed (asymmetric retrieval, REQ-MODELSELECTION-5).
Risk: a model paired with the wrong prefix degrades ranking silently. The
registry is the single place that pairs a model with its prefix; no call
site hardcodes a prefix (DWG1.3).

## D-PHUSE-30: Global selection config; the store records its model

The selected model persists in `~/.cache/phuse/config.json` (key `model`,
default `all-MiniLM-L6-v2`): one selection for all repositories, written by
`phuse setup --model <name>` (REQ-MODELSELECTION-4). The store records the
embedder that produced its vectors in a new `meta(key, value)` table,
written when the first vectors are stored. The config is the intent; the
`meta` marker is the fact; the guard compares them (D-PHUSE-31,
REQ-MODELSELECTION-5). Risk: vectors from different embedders in one store
corrupt cosine ranking silently. No command writes vectors before the guard
passes. The schema map gains its `meta` row together with the DDL in the
implementation PR. Implementation latitude: config parsing details and key
names (DWG1.5).

## D-PHUSE-31: Missing marker reads as MiniLM; mismatch aborts with a rebuild instruction

A store without a `meta` marker was created before D-PHUSE-30; only
`all-MiniLM-L6-v2` has ever written such vectors, so a missing marker reads
as `all-MiniLM-L6-v2` (REQ-MODELSELECTION-2). Existing indexes stay valid
without a forced rebuild. A store indexed by the hash embedder (D-PHUSE-8)
carries the marker `hash`: semantic queries against hash vectors are
equally meaningless, so the marker records the actual embedder, and the
guard covers both cases. When the active embedder differs from the store's
marker, `q` and `index` fail with exit code 2 and print the
`phuse index --full` instruction on stderr; `sym` and `status` do not touch
vectors and pass through. `phuse index --full` with the selected model
drops and recreates the store: derived data, D-PHUSE-22 precedent
(REQ-MODELSELECTION-5). The guard runs in `main()` before any embedding or
vector write.
