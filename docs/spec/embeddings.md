---
aspect: EMBEDDINGS
---

## S-EMBEDDINGS-1: Embeddings



### REQ-EMBEDDINGS-1: Default model
The default embedding model MUST be `all-MiniLM-L6-v2` (quantized ONNX,
384 dimensions), loaded from `~/.cache/phuse/models/`. A default installation
MUST include the runtime dependencies that load the model (`onnxruntime`,
`tokenizers`).

### REQ-EMBEDDINGS-2: Model setup
`phuse setup` MUST download the tokenizer and the model into
`~/.cache/phuse/models/`. `phuse setup` MUST skip existing files.

### REQ-EMBEDDINGS-3: Degraded mode
Without the model, phuse MUST fall back to a deterministic hash embedder and
MUST print a warning to stderr. `--strict` MUST abort with exit code 2 instead.
