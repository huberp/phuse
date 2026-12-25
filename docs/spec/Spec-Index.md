---
managed: convention
desc: "Index of specification sections and their requirements"
see: "docs/spec-writing-guardrails.md#process"
---

# phuse — Specification (Prototype)

Requirements for the local-only semantic code search prototype. Every requirement
carries a stable anchor (`REQ-<ASPECT>-<NN>`, with the owning file's frontmatter
aspect per WG29) as its own heading; sections carry `S-<ASPECT>-<NN>` anchors.
Anchors are never renumbered or reused. The spec is split by aspect: one file
owns one `S-<ASPECT>-<NN>` section.

## Sections

| File | Section | Contents |
| --- | --- | --- |
| [scope.md](scope.md) | S-SCOPE-1 | Scope (REQ-SCOPE-1 to 4) |
| [indexing.md](indexing.md) | S-INDEXING-1 | Indexing (REQ-INDEXING-1 to 7) |
| [chunking.md](chunking.md) | S-CHUNKING-1 | Code chunking (REQ-CHUNKING-1 to 14) |
| [prose.md](prose.md) | S-PROSE-1 | Prose chunking (REQ-PROSE-1 to 3) |
| [relationships.md](relationships.md) | S-RELATIONSHIPS-1 | Relationships (REQ-RELATIONSHIPS-1 to 9) |
| [query.md](query.md) | S-QUERY-1 | Query (REQ-QUERY-1 to 10) |
| [correction.md](correction.md) | S-CORRECTION-1 | Query correction (REQ-CORRECTION-1 to 5) |
| [embeddings.md](embeddings.md) | S-EMBEDDINGS-1 | Embeddings (REQ-EMBEDDINGS-1 to 3) |
| [robustness.md](robustness.md) | S-ROBUSTNESS-1 | Robustness (REQ-ROBUSTNESS-1 to 2) |
| [graph-export.md](graph-export.md) | S-GRAPHEXPORT-1 | Graph export, file nodes and PCA layout (REQ-GRAPHEXPORT-1 to 32) |
| [graph-clustering.md](graph-clustering.md) | S-GRAPHCLUSTERING-1 | Graph clustering layout (REQ-GRAPHCLUSTERING-1 to 14) |
| [graph-similarity.md](graph-similarity.md) | S-GRAPHSIMILARITY-1 | Graph similarity edges (REQ-GRAPHSIMILARITY-1 to 19) |
| [model-selection.md](model-selection.md) | S-MODELSELECTION-1 | Model selection (REQ-MODELSELECTION-1 to 5) |
| [agent-tool.md](agent-tool.md) | S-AGENTTOOL-1 | Agent tool surface (REQ-AGENTTOOL-1 to 7) |

## Rules

- This directory is the source of truth for behavior. It wins over every other document.
- A requirement lives in exactly one file. The owning section anchor names the file.
- Each file declares its aspect in frontmatter (WG29). New requirements take the next free `REQ-<ASPECT>-<NN>` number in the file. Anchors are never renumbered or reused.
- The domain terms are listed in [Glossary.md](Glossary.md); a change that adds or renames a term updates it in the same change.
- Write spec text per [docs/writing-guardrails.md](../writing-guardrails.md) and [docs/spec-writing-guardrails.md](../spec-writing-guardrails.md).
- Design decisions live in [docs/design/](../design/Design-Index.md); each decision names the requirements it serves.
