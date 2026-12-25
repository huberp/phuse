---
managed: convention
desc: "Index of design decisions and their owning aspect files"
see: "docs/design-writing-guardrail.md#maintenance-and-review"
---

# phuse — Design (Prototype)

Implementation decisions for the requirements from [spec/Spec-Index.md](../spec/Spec-Index.md).
Every decision carries a stable anchor (`D-<PROJECT>-<NN>`, WG25) as its own heading and names the
requirements it serves. Anchors are never renumbered or reused. The design is split
by aspect, mirroring the spec split: one file owns the decisions for one aspect and
declares that aspect in its frontmatter (WG29, DWG13).

## Decision index

| D-PHUSE-1 | Library layer without a service; the CLI is a thin consumer | REQ-SCOPE-1, REQ-SCOPE-3, REQ-SCOPE-4 |
| D-PHUSE-2 | Symbol-boundary chunking from the tree-sitter AST | REQ-CHUNKING-1 |
| D-PHUSE-3 | Embedding text order: doc comment, context, symbol, signature, body | REQ-CHUNKING-3 |
| D-PHUSE-4 | Doc comments attach to the following chunk | REQ-CHUNKING-2 |
| D-PHUSE-5 | Split large functions, merge small declarations | REQ-CHUNKING-4, REQ-CHUNKING-5 |
| D-PHUSE-6 | Line-window fallback on parser errors | REQ-CHUNKING-6 |
| D-PHUSE-7 | Quantized ONNX MiniLM via `onnxruntime` + `tokenizers` | REQ-EMBEDDINGS-1, REQ-EMBEDDINGS-2 |
| D-PHUSE-8 | Deterministic hash embedder as degraded mode | REQ-EMBEDDINGS-3 |
| D-PHUSE-9 | One SQLite file per repo with FTS5 | REQ-INDEXING-5 |
| D-PHUSE-10 | Vectors as float32 BLOBs with NumPy brute force | REQ-QUERY-1 |
| D-PHUSE-11 | WAL mode and transactional per-file replacement | REQ-ROBUSTNESS-1, REQ-ROBUSTNESS-2 |
| D-PHUSE-12 | Hybrid retrieval via Reciprocal Rank Fusion | REQ-QUERY-1 |
| D-PHUSE-13 | Graph expansion instead of relationship chunks | REQ-RELATIONSHIPS-1 to REQ-RELATIONSHIPS-4 |
| D-PHUSE-14 | CLI contract: exit codes 0/1/2, `--json`, no prompts | REQ-QUERY-2 to REQ-QUERY-5 |
| D-PHUSE-15 | Accepted gap: `#ifdef` branches indexed twice | REQ-CHUNKING-1 |
| D-PHUSE-16 | Typo-tolerant query correction via trigram overlap + edit distance against an index vocabulary | REQ-CORRECTION-1 to REQ-CORRECTION-5 |
| D-PHUSE-17 | Heading-based prose chunker for `spec/` + `docs/` Markdown | REQ-PROSE-1, REQ-PROSE-2 |
| D-PHUSE-18 | Spec anchors (`S\|REQ\|D-<NAME>-<NN>`, any identifier) as chunk aliases findable via `phuse sym` | REQ-PROSE-3 |
| D-PHUSE-19 | One unified ranking with a post-fusion `--kind` filter | REQ-QUERY-6 |
| D-PHUSE-20 | Heading hierarchy as `contains` edges | REQ-RELATIONSHIPS-5 |
| D-PHUSE-21 | GraphML export via `xml.etree`; resolve endpoints before kind filtering; citation targets and `serves` endpoints use D-PHUSE-45 | REQ-GRAPHEXPORT-1 to REQ-GRAPHEXPORT-12 |
| D-PHUSE-22 | Edges carry their source file; per-file replacement on re-index | REQ-RELATIONSHIPS-6 |
| D-PHUSE-23 | Symbols from the full declarator path: qualified identifiers keep every `Class::` segment | REQ-CHUNKING-7 |
| D-PHUSE-24 | Incremental maintenance without a watcher; fixed file selection and canonical path keys | REQ-INDEXING-2, REQ-INDEXING-3, REQ-INDEXING-4, REQ-INDEXING-7 |
| D-PHUSE-25 | Per-language chunker modules behind one dispatch seam; `tree-sitter-python` as a core dependency | REQ-INDEXING-6, REQ-CHUNKING-8 |
| D-PHUSE-26 | Python constructs mapped onto the existing chunk model; dotted symbols normalized to `::` | REQ-CHUNKING-8 to REQ-CHUNKING-12 |
| D-PHUSE-27 | Manual graph workflow: full GraphML rendered to PNG artifact via `scripts/render_graph.py` | REQ-GRAPHEXPORT-1 |
| D-PHUSE-28 | Referential integrity: three declared foreign keys enforced per connection; edges stay symbol-referenced by design | REQ-ROBUSTNESS-2 |
| D-PHUSE-29 | Model registry: name → tokenizer, quantized ONNX, dimension, per-model query prefix | REQ-MODELSELECTION-1, REQ-MODELSELECTION-3 |
| D-PHUSE-30 | Selection persists in a global config; the store records its embedder in a `meta` table | REQ-MODELSELECTION-4, REQ-MODELSELECTION-5 |
| D-PHUSE-31 | Missing marker reads as MiniLM; embedder mismatch fails rc 2 with a `phuse index --full` instruction | REQ-MODELSELECTION-2, REQ-MODELSELECTION-5 |
| D-PHUSE-32 | Raw cosine `sim` beside the rank-relative fused score; expansion carries its own sim, unfiltered | REQ-QUERY-7 |
| D-PHUSE-33 | Model-specific minimum similarity from the registry (0.30/0.55/0.20), uniform including hash; FTS-matched results bypass | REQ-QUERY-8, REQ-QUERY-9 |
| D-PHUSE-34 | The MCP server executes the CLI in a subprocess per tool call | REQ-AGENTTOOL-2, REQ-AGENTTOOL-4, REQ-AGENTTOOL-7 |
| D-PHUSE-35 | Staleness walk without embedding; refresh reuses the incremental index path | REQ-AGENTTOOL-3 |
| D-PHUSE-36 | `phuse[mcp]` pins the SDK line for specification 2026-07-28 | REQ-AGENTTOOL-1, REQ-AGENTTOOL-7 |
| D-PHUSE-37 | GraphML-only file nodes derived from exported chunk paths; `chunk-of` edges obey the relation filter and never enter the store or query | REQ-GRAPHEXPORT-5, REQ-GRAPHEXPORT-13 to REQ-GRAPHEXPORT-16 |
| D-PHUSE-38 | Export-only NumPy PCA projection with deterministic centroid and grid layout; no store or query changes | REQ-GRAPHEXPORT-17 to REQ-GRAPHEXPORT-30 |
| D-PHUSE-39 | Anchor-heading prose sections always get their own chunk; the 200-character merge applies only to sections without an anchor in their heading | REQ-PROSE-2 |
| D-PHUSE-40 | Drift gates: no `todo` matrix rows; Spec-Index requirement ranges equal the spec file count | REQ-SCOPE-2 |
| D-PHUSE-41 | Anchor references in `src/`, `tests/`, `scripts/` resolve; `phuse-fixture` markers exempt fake anchors | REQ-SCOPE-2 |
| D-PHUSE-42 | `ruff check` with rules E and F (E501 ignored) in CI | REQ-SCOPE-2 |
| D-PHUSE-43 | `tests:` comments above test definitions bind tests to REQ/D anchors; the drift check ties them to matrix rows both ways | REQ-SCOPE-2 |
| D-PHUSE-44 | `implements:` comments above code definitions bind code to REQ/D anchors; `scripts/report_coverage.py` reports gaps without failing | REQ-SCOPE-2 |
| D-PHUSE-45 | Citation comments become `implements`/`tests` edges to anchors resolved from indexed headings at read time; never embedded | REQ-RELATIONSHIPS-7, REQ-RELATIONSHIPS-8, REQ-GRAPHEXPORT-6, REQ-CHUNKING-13 |
| D-PHUSE-46 | Cluster hierarchy via scipy as a base dependency: condensed cosine `pdist`, average `linkage`, `maxclust` cut into at most 6 clusters | REQ-GRAPHCLUSTERING-2 to REQ-GRAPHCLUSTERING-6, REQ-GRAPHCLUSTERING-12 |
| D-PHUSE-47 | Clustering layout reuses the PCA coordinate machinery and adds the `phuse_cluster` int node key with sentinel 0 | REQ-GRAPHCLUSTERING-1, REQ-GRAPHCLUSTERING-7 to REQ-GRAPHCLUSTERING-14 |
| D-PHUSE-48 | Design guardrail lint (field order, `Serves:` resolution, status, traceability warning) in the anchor check | REQ-SCOPE-2 |
| D-PHUSE-49 | Guardrail rule identifiers `WG`/`SWG`/`DWG` are file-scoped, gapless, one per line, and resolve | REQ-SCOPE-2 |
| D-PHUSE-50 | Time budgets are verified by benchmark tests (median of 3 calls) | REQ-CHUNKING-14, REQ-QUERY-10 |
| D-PHUSE-51 | Glossary lint: unique alphabetical terms, each citing a defined anchor | REQ-SCOPE-2 |
| D-PHUSE-52 | Optional `Contract:` field in decisions, checked for position and clause prefix | REQ-SCOPE-2 |
| D-PHUSE-53 | Store.replace_file contract: all-or-nothing file replacement | REQ-INDEXING-1, REQ-INDEXING-2, REQ-INDEXING-3 |
| D-PHUSE-54 | chunk_source contract: one result per file, dispatch by extension | REQ-CHUNKING-1, REQ-CHUNKING-6, REQ-CHUNKING-8 |
| D-PHUSE-55 | Embedder contract: 384-dimension unit vectors, one vector per text | REQ-EMBEDDINGS-1, REQ-EMBEDDINGS-3 |
| D-PHUSE-56 | Tool descriptions live in the tool decorators; client setup lives in `docs/agent-tool.md` | REQ-AGENTTOOL-5, REQ-AGENTTOOL-6 |
| D-PHUSE-57 | One module owns project-neutral paths, scan rules, guardrail settings and shared grammar for spec-driven checks | REQ-SCOPE-2 |
| D-PHUSE-58 | Design-Index decision rows become `serves` edges between anchors, owned by the index file and resolved by D-PHUSE-45 | REQ-RELATIONSHIPS-9, REQ-RELATIONSHIPS-6, REQ-GRAPHEXPORT-6 |
| D-PHUSE-59 | Full-text query construction: quoted prefix terms joined with `OR`, never raw FTS5 syntax | REQ-QUERY-1, REQ-QUERY-8 |
| D-PHUSE-60 | `aspect:` frontmatter names a file's aspect; the decision prefix derives from `project_id`; a design aspect matches its Design-Index section | REQ-SCOPE-2 |
| D-PHUSE-61 | Blockwise NumPy pair similarity over all embeddings; neighbour sets ordered by similarity, then lower chunk id | REQ-GRAPHSIMILARITY-2 to REQ-GRAPHSIMILARITY-7, REQ-GRAPHSIMILARITY-17 |
| D-PHUSE-62 | `--similar threshold\|knn\|mutual` with mode-scoped `--sim-k`/`--sim-min`, per-mode defaults, and exit 2 for invalid or unused values | REQ-GRAPHSIMILARITY-1, REQ-GRAPHSIMILARITY-8 to REQ-GRAPHSIMILARITY-10 |
| D-PHUSE-63 | Similarity export refuses a store whose embedder marker is `hash` | REQ-GRAPHSIMILARITY-11 |
| D-PHUSE-64 | Every edge carries a double `weight`: 1 for stored and `chunk-of` edges, the pair similarity for `similar` edges | REQ-GRAPHEXPORT-31, REQ-GRAPHEXPORT-32, REQ-GRAPHSIMILARITY-12, REQ-GRAPHSIMILARITY-15 |
| D-PHUSE-65 | Similarity edges are an export-only projection between exported chunks; no layout, store, or query impact | REQ-GRAPHSIMILARITY-13, REQ-GRAPHSIMILARITY-14, REQ-GRAPHSIMILARITY-16, REQ-GRAPHSIMILARITY-18, REQ-GRAPHSIMILARITY-19 |

## Files

| File | Title | Spec section |
| --- | --- | --- |
| [scope.md](scope.md) | Scope | S-SCOPE-1 |
| [indexing.md](indexing.md) | Indexing & Store | S-INDEXING-1 |
| [chunking.md](chunking.md) | Chunking | S-CHUNKING-1 |
| [relationships.md](relationships.md) | Relationships | S-RELATIONSHIPS-1 |
| [query.md](query.md) | Query & Ranking | S-QUERY-1 |
| [embeddings.md](embeddings.md) | Embeddings | S-EMBEDDINGS-1 |
| [model-selection.md](model-selection.md) | Model Selection | S-MODELSELECTION-1 |
| [robustness.md](robustness.md) | Robustness | S-ROBUSTNESS-1 |
| [graph-export.md](graph-export.md) | Graph Export | S-GRAPHEXPORT-1 |
| [graph-clustering.md](graph-clustering.md) | Graph Clustering | S-GRAPHCLUSTERING-1 |
| [graph-similarity.md](graph-similarity.md) | Graph Similarity | S-GRAPHSIMILARITY-1 |
| [prose.md](prose.md) | Prose & Anchors | S-PROSE-1 |
| [correction.md](correction.md) | Query Correction | S-CORRECTION-1 |
| [agent-tool.md](agent-tool.md) | Agent Tool | S-AGENTTOOL-1 |

## Rules

1. Decisions are global: an anchor keeps its form `D-<PROJECT>-<NN>` regardless of file.
2. A decision lives in exactly one file. The mapping above is normative.
3. This index lists every `D-<PROJECT>-<NN>` anchor. It MUST stay complete.
4. New decisions append the next free number. Existing anchors are never renumbered or reused.
5. Editing a decision means editing its owning file and, when the one-line summary changes, the index row here.
