---
aspect: MODELSELECTION
---

## S-MODELSELECTION-1: Model selection

The default model contract (REQ-EMBEDDINGS-1 to 3) stays valid. This file
adds named model selection on top of it.

### REQ-MODELSELECTION-1: Model registry

A known-model registry MUST map a model name to its tokenizer file, its
quantized ONNX file, and its vector dimension. The registry MUST contain
`all-MiniLM-L6-v2` (384 dimensions) and `bge-small-en-v1.5` (384 dimensions).

### REQ-MODELSELECTION-2: Default unchanged

The default model MUST remain `all-MiniLM-L6-v2`. Behavior of every command
without `--model` selection MUST NOT change.

### REQ-MODELSELECTION-3: Setup by name

`phuse setup --model <name>` MUST download the named model's files into
`~/.cache/phuse/models/<name>/`. `phuse setup --model <name>` MUST fail with
exit code 2 for an unknown name and MUST list all known names on stderr.

### REQ-MODELSELECTION-4: Selection persists

The selected model MUST persist across invocations until a later
`phuse setup --model <name>` changes it.

### REQ-MODELSELECTION-5: Model-bound vectors

Indexing and querying MUST embed with the selected model. A store whose
stored vectors were produced by a different model MUST NOT be queried or
extended; the command MUST fail with exit code 2 and MUST instruct a
`phuse index --full` rebuild.
