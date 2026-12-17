# phuse — Specification (Prototype)

Requirements for the local-only semantic code search prototype. Every requirement
carries a stable anchor (`REQ-PHUSE-NN`) as its own heading; sections carry
`S-PHUSE-NN` anchors. Anchors are never renumbered or reused. The spec is split
by aspect: one file owns one `S-PHUSE-NN` section.

## Sections

| File | Section | Contents |
| --- | --- | --- |
| [scope.md](scope.md) | S-PHUSE-01 | Scope (REQ-PHUSE-01 to 04) |
| [indexing.md](indexing.md) | S-PHUSE-02 | Indexing (REQ-PHUSE-05 to 09, 45) |
| [chunking.md](chunking.md) | S-PHUSE-03 | Code chunking (REQ-PHUSE-10 to 15, 44, 46 to 50) |
| [prose.md](prose.md) | S-PHUSE-09 | Prose chunking (REQ-PHUSE-35 to 37) |
| [relationships.md](relationships.md) | S-PHUSE-04 | Relationships (REQ-PHUSE-16 to 19, 38, 43) |
| [query.md](query.md) | S-PHUSE-05 | Query (REQ-PHUSE-20 to 24, 39) |
| [correction.md](correction.md) | S-PHUSE-10 | Query correction (REQ-PHUSE-30 to 34) |
| [embeddings.md](embeddings.md) | S-PHUSE-06 | Embeddings (REQ-PHUSE-25 to 27) |
| [robustness.md](robustness.md) | S-PHUSE-07 | Robustness (REQ-PHUSE-28, 29) |
| [graph-export.md](graph-export.md) | S-PHUSE-08 | Graph export (REQ-PHUSE-40 to 42) |

## Rules

- This directory is the source of truth for behavior. It wins over every other document.
- A requirement lives in exactly one file. The owning section anchor names the file.
- New sections take the next free `S-PHUSE-NN` number. Anchors are never renumbered or reused.
- Write spec text per [docs/spec-writing-guardrails.md](../spec-writing-guardrails.md).
- Design decisions live in [docs/design/](../design/README.md); each decision names the requirements it serves.
