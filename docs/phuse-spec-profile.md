# phuse Spec Writing Guardrail Profile

## Scope and adoption in phuse

The spec ([docs/spec/](spec/README.md)) stays the source of truth. These guardrails govern *writing style* only.

| Rule group | Adoption |
| --- | --- |
| G1.2–G1.6, G3.4–G3.14, G4, G6 | **Adopted** for new and edited text. |
| G1.1 | **Adopted with a change**: only self-invented abbreviations and acronyms are banned (see G1.1). |
| G2.1, G2.1a | **Not required.** The spec keeps the existing section layout (`## S-<SLUG>-<NN>: Title`, `### REQ-<SLUG>-<NN>: Title`). |
| G2.3 | **Adopted** as a guideline (about 200 lines per file; split longer concerns). |
| G3.1, G3.2 | **Relaxed**: prefer one fact per sentence and 25 words or fewer in new text; no retroactive rewrite. |
| G5.1, G5.2 | **Partially adopted**: no glossary exists; [docs/spec/README.md](spec/README.md) is the section index. |
| G4.3 | **Adopted**: link the verifying test in [docs/test-matrix.md](test-matrix.md). |
| G6.3 anchor format | Adapted: all anchors share the `<KIND>-<NAME>-<NN>` grammar — `S-<SLUG>-<NN>` for sections (slug = frontmatter), `REQ-<SLUG>-<NN>` for requirements, `D-PHUSE-<NN>` for decisions (project identifier). An anchor is the heading prefix (`## S-<SLUG>-<NN>: Title`); renaming the title does not touch the anchor. Never renumber or reuse an anchor. Enforced by `scripts/check_anchors.py` (CI). |
