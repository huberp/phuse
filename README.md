# phuse — local-only semantic code search (Prototype)

Semantic search over a C/C++ and Python codebase and its Markdown spec and design documents, fully local: tree-sitter chunking,
optional ONNX embeddings, SQLite + FTS5 hybrid retrieval with graph expansion
over class relationships. A CLI for indexing and queries, plus a library layer
(`phuse.store`, `phuse.indexer`, `phuse.query`) with no network service.

phuse is a self-contained repository: code, tests, spec, and design live here
(`docs/spec/`, `docs/design/`). It was extracted from the phu-sequential
plugin repository; that repository no longer carries the phuse sources.

## Installation

```bash
pip install "phuse @ git+https://github.com/huberp/phuse.git"   # from GitHub
pip install -e ".[dev]"                                        # from the repository root (development)
phuse setup                      # one-time: downloads the default model (~23 MB) — the only network use
phuse setup --model bge-small-en-v1.5   # alternative, more capable retrieval model (~35 MB)
```

Without the model, everything keeps working with a non-semantic hash embedder
(`--strict` prevents the degradation).

Models are selected with `phuse setup --model <name>` and persist globally in
`~/.cache/phuse/config.json`; the registry knows `all-MiniLM-L6-v2` (default)
and `bge-small-en-v1.5`. Vectors are bound to the embedder that produced them:
`q` and `index` fail with exit code 2 against a store built by a different
embedder, and one `phuse index --full` rebinds the store.

## Usage

```bash
phuse index --repo .              # incremental (only changed files)
phuse index --repo . --full       # rebuild everything
phuse q  "how are lane parameters serialized?" -k 10
phuse q  "what does the spec say about lane restart" --kind spec   # only spec/docs chunks
phuse q  "what is rendevouzes doing" -k 5        # typo-tolerant: prints `note: corrected 'rendevouzes' -> 'rendezvous'`
phuse q  "..." --no-correct                      # disable query correction
phuse q  "InputRendezvous" --json -k 5           # real symbol of this repo
phuse sym REQ-<ASPECT>-3                           # spec anchors via aliases: S|REQ|D-<NAME>-<NN>
phuse graph --out phuse.graphml                  # full graph as GraphML (Gephi, yEd, Cytoscape, NetworkX)
phuse graph --kind code --rel inherits,calls     # filtered subgraph
phuse graph --layout pca                         # PCA coordinates (`x`, `y`) on every node
phuse graph --layout clustering                  # PCA coordinates plus `phuse_cluster` node attribute
phuse graph --similar mutual                     # add weighted `similar` edges between related chunks
phuse status
```

Exit codes: `0` hits/ok, `1` no hits, `2` error. `--json` returns
machine-readable references (`path`, `line_start`, `symbol`, `score`, `via`,
`snippet`).

Two optional layouts enrich the export with coordinates computed from the
stored embeddings: `--layout pca` adds numeric `x`/`y` from a PCA projection
of all indexed embeddings, `--layout clustering` adds the same coordinates
plus an integer `phuse_cluster` attribute from average-linkage clustering
over cosine distances (at most 6 clusters; `0` marks file and external
nodes) — map it to a partition/color in Gephi. Behavior:
[docs/spec/graph-export.md](docs/spec/graph-export.md),
[docs/spec/graph-clustering.md](docs/spec/graph-clustering.md).

`--similar threshold|knn|mutual` adds `similar` edges between chunks whose
embeddings are close, so chunks without stored relations stop forming
islands. `threshold` links every pair with cosine at least `--sim-min`
(default 0.7); `knn` links each chunk to its `--sim-k` nearest chunks
(default 5); `mutual` keeps only pairs that are in each other's `--sim-k`
nearest chunks (default 10) with cosine at least `--sim-min` (default 0.5).
Every edge carries a `weight` attribute (the cosine for `similar`, 1
otherwise) that Gephi layouts use. The option needs model embeddings and
exits with code 2 on an index built with the hash embedder. Behavior:
[docs/spec/graph-similarity.md](docs/spec/graph-similarity.md).

## Architecture in one sentence

`chunker.py` (tree-sitter-cpp, symbol chunks + relationship edges) →
`prose.py` (heading-based Markdown chunking for `spec/` + `docs/`, anchor
aliases, `contains` hierarchy edges) → `indexer.py` (incremental via SHA-256)
→ `store.py` (SQLite: FTS5, vectors, edges, aliases, vocabulary) → `query.py`
(BM25 + cosine, RRF fusion, typo-tolerant query correction, `--kind` filter,
1-hop expansion) → `cli.py`. `graph.py` exports the stored graph as GraphML
for external tools such as Gephi.

Details and rationale: [docs/design/Design-Index.md](docs/design/Design-Index.md), requirements:
[docs/spec/Spec-Index.md](docs/spec/Spec-Index.md). End-user explanation of the
algorithm: [docs/how-it-works.md](docs/how-it-works.md). Using phuse as an
LLM agent tool (MCP): [docs/agent-tool.md](docs/agent-tool.md).
