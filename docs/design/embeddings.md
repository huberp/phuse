# phuse — Design: Embeddings

Design decisions for the S-PHUSE-06 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[README.md](README.md).

## D-PHUSE-07: Quantized ONNX MiniLM

The model is `Xenova/all-MiniLM-L6-v2` (quantized ONNX, 384 dim) via
`onnxruntime` + `tokenizers`, deliberately without
`sentence-transformers`/`transformers` to keep the dependency load small. Mean
pooling over the attention mask, L2 normalization; cosine similarity is
therefore a dot product (REQ-PHUSE-25). `phuse setup` downloads the tokenizer
and model once and skips files that already exist (REQ-PHUSE-26).
`onnxruntime` and `tokenizers` ship as core dependencies: `phuse setup`
downloads a model the installation must load, and an optional extra would
degrade every plain installation to the hash embedder (REQ-PHUSE-25).

## D-PHUSE-08: Deterministic hash embedder as degraded mode

Without the model, a deterministic hash embedder takes over (feature hashing,
384 dim). It is not semantic: vector ranking carries no semantic signal, but
FTS5 remains fully functional, and tests run deterministically without a model
download. `--strict` aborts instead (REQ-PHUSE-27).
