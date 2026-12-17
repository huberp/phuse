## S-PHUSE-06: Embeddings



### REQ-PHUSE-25: Default model
The default embedding model MUST be `all-MiniLM-L6-v2` (quantized ONNX,
384 dimensions), loaded from `~/.cache/phuse/models/`. A default installation
MUST include the runtime dependencies that load the model (`onnxruntime`,
`tokenizers`).

### REQ-PHUSE-26: Model setup
`phuse setup` MUST download the tokenizer and the model into
`~/.cache/phuse/models/`. `phuse setup` MUST skip existing files.

### REQ-PHUSE-27: Degraded mode
Without the model, phuse MUST fall back to a deterministic hash embedder and
MUST print a warning to stderr. `--strict` MUST abort with exit code 2 instead.
