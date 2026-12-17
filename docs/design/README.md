# phuse — Design (Prototype)

Implementation decisions for the requirements from [spec/README.md](../spec/README.md).
Every decision carries a stable anchor (`D-PHUSE-NN`) as its own heading and names the
requirements it serves. Anchors are never renumbered or reused. The design is split
by aspect, mirroring the spec split: one file owns the decisions for one aspect.

## Decision index

| D-PHUSE-01 | Library layer without a service; the CLI is a thin consumer | REQ-PHUSE-01, REQ-PHUSE-03, REQ-PHUSE-04 |
| D-PHUSE-02 | Symbol-boundary chunking from the tree-sitter AST | REQ-PHUSE-10 |
| D-PHUSE-03 | Embedding text order: doc comment, context, symbol, signature, body | REQ-PHUSE-12 |
| D-PHUSE-04 | Doc comments attach to the following chunk | REQ-PHUSE-11 |
| D-PHUSE-05 | Split large functions, merge small declarations | REQ-PHUSE-13, REQ-PHUSE-14 |
| D-PHUSE-06 | Line-window fallback on parser errors | REQ-PHUSE-15 |
| D-PHUSE-07 | Quantized ONNX MiniLM via `onnxruntime` + `tokenizers` | REQ-PHUSE-25, REQ-PHUSE-26 |
| D-PHUSE-08 | Deterministic hash embedder as degraded mode | REQ-PHUSE-27 |
| D-PHUSE-09 | One SQLite file per repo with FTS5 | REQ-PHUSE-09 |
| D-PHUSE-10 | Vectors as float32 BLOBs with NumPy brute force | REQ-PHUSE-20 |
| D-PHUSE-11 | WAL mode and transactional per-file replacement | REQ-PHUSE-28, REQ-PHUSE-29 |
| D-PHUSE-12 | Hybrid retrieval via Reciprocal Rank Fusion | REQ-PHUSE-20 |
| D-PHUSE-13 | Graph expansion instead of relationship chunks | REQ-PHUSE-16 to REQ-PHUSE-19 |
| D-PHUSE-14 | CLI contract: exit codes 0/1/2, `--json`, no prompts | REQ-PHUSE-21 to REQ-PHUSE-24 |
| D-PHUSE-15 | Accepted gap: `#ifdef` branches indexed twice | REQ-PHUSE-10 |
| D-PHUSE-16 | Typo-tolerant query correction via trigram overlap + edit distance against an index vocabulary | REQ-PHUSE-30 to REQ-PHUSE-34 |
| D-PHUSE-17 | Heading-based prose chunker for `spec/` + `docs/` Markdown | REQ-PHUSE-35, REQ-PHUSE-36 |
| D-PHUSE-18 | Spec anchors (`S\|REQ\|D-<NAME>-<NN>`, any identifier) as chunk aliases findable via `phuse sym` | REQ-PHUSE-37 |
| D-PHUSE-19 | One unified ranking with a post-fusion `--kind` filter | REQ-PHUSE-39 |
| D-PHUSE-20 | Heading hierarchy as `contains` edges; code↔spec cross-link deferred | REQ-PHUSE-38 |
| D-PHUSE-21 | GraphML export via stdlib `xml.etree`; ids are chunk ids; unresolved endpoints become external nodes in unfiltered exports, cause edge drops under a kind filter | REQ-PHUSE-40 to REQ-PHUSE-42 |
| D-PHUSE-22 | Edges carry their source file; per-file replacement on re-index | REQ-PHUSE-43 |
| D-PHUSE-23 | Symbols from the full declarator path: qualified identifiers keep every `Class::` segment | REQ-PHUSE-44 |
| D-PHUSE-24 | Incremental maintenance without a watcher; fixed file selection | REQ-PHUSE-06, REQ-PHUSE-07, REQ-PHUSE-08 |
| D-PHUSE-25 | Per-language chunker modules behind one dispatch seam; `tree-sitter-python` as a core dependency | REQ-PHUSE-45, REQ-PHUSE-46 |
| D-PHUSE-26 | Python constructs mapped onto the existing chunk model; dotted symbols normalized to `::` | REQ-PHUSE-46 to REQ-PHUSE-50 |

## Files

| File | Aspect | Spec section |
| --- | --- | --- |
| [scope.md](scope.md) | Scope | S-PHUSE-01 |
| [indexing.md](indexing.md) | Indexing & Store | S-PHUSE-02 |
| [chunking.md](chunking.md) | Chunking | S-PHUSE-03 |
| [relationships.md](relationships.md) | Relationships | S-PHUSE-04 |
| [query.md](query.md) | Query & Ranking | S-PHUSE-05 |
| [embeddings.md](embeddings.md) | Embeddings | S-PHUSE-06 |
| [robustness.md](robustness.md) | Robustness | S-PHUSE-07 |
| [graph-export.md](graph-export.md) | Graph Export | S-PHUSE-08 |
| [prose.md](prose.md) | Prose & Anchors | S-PHUSE-09 |
| [correction.md](correction.md) | Query Correction | S-PHUSE-10 |

## Rules

1. Decisions are global: an anchor keeps its form `D-PHUSE-NN` regardless of file.
2. A decision lives in exactly one file. The mapping above is normative.
3. The index in this README lists every `D-PHUSE-NN` anchor. It MUST stay complete.
4. New decisions append the next free number. Existing anchors are never renumbered or reused.
5. Editing a decision means editing its owning file and, when the one-line summary changes, the index row here.
