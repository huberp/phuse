---
slug: EMBEDDINGS
---

# phuse — Design: Embeddings

Design decisions for the S-EMBEDDINGS-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-7: Quantized ONNX MiniLM

The model is `Xenova/all-MiniLM-L6-v2` (quantized ONNX, 384 dim) via
`onnxruntime` + `tokenizers`, deliberately without
`sentence-transformers`/`transformers` to keep the dependency load small. Mean
pooling over the attention mask, L2 normalization; cosine similarity is
therefore a dot product (REQ-EMBEDDINGS-1). `phuse setup` downloads the tokenizer
and model once and skips files that already exist (REQ-EMBEDDINGS-2).
`onnxruntime` and `tokenizers` ship as core dependencies: `phuse setup`
downloads a model the installation must load, and an optional extra would
degrade every plain installation to the hash embedder (REQ-EMBEDDINGS-1).

## D-PHUSE-8: Deterministic hash embedder as degraded mode

Without the model, a deterministic hash embedder takes over (feature hashing,
384 dim). It is not semantic: vector ranking carries no semantic signal, but
FTS5 remains fully functional, and tests run deterministically without a model
download. `--strict` aborts instead (REQ-EMBEDDINGS-3).

## D-PHUSE-55: Embedder contract

Serves: REQ-EMBEDDINGS-1, REQ-EMBEDDINGS-3
Decision: The ONNX embedder and the hash embedder share one interface, so the store and the query path do not depend on which one is active.
Risk: vectors of different dimension or scale in one index make cosine scores meaningless.
Constraint: an embedder MUST expose `id` and `dim`, and `embed_batch` and `embed_query` MUST return rows of that dimension.
Contract: pre: `texts` is a list of strings; post: `embed_batch` and `embed_query` return one row per text with `dim` (384) columns and unit L2 norm; inv: the index stores vectors of one embedder `id` only (D-PHUSE-53).
RejectedAlternatives: normalizing in the store (rejected: every caller would need to know which embedder produced the vector).
