# Agent Instructions for phuse

Local-only semantic code search prototype (Python, tree-sitter chunking, ONNX embeddings, SQLite + FTS5).

## Rules for every change

1. **Spec first**: [docs/spec/](docs/spec/Spec-Index.md) is the source of truth for behavior (cited as `S-<ASPECT>-<NN>`, `REQ-<ASPECT>-<NN>` with the owning file's frontmatter aspect); [docs/spec/Spec-Index.md](docs/spec/Spec-Index.md) is the section index. It wins over every other document. Stop and ask the user when the spec and design give no answer. This applies to every choice the design does not resolve, regardless of how small the choice looks. Do not resolve an unresolved question through an unstated assumption, default, or behavior (DWG16–DWG18). Choices the design resolves or leaves open as mechanics (internal data structures, private helper names, local algorithms) are yours to make; note them in one line in your summary.
2. **Design second**: implementation follows [docs/design/Design-Index.md](docs/design/Design-Index.md) (decisions `D-<PROJECT>-<NN>`); each decision names the requirements it serves. The spec takes precedence when a design conflicts with specified behavior; reconcile the design with the spec before implementation proceeds (DWG19–DWG20).
3. **Decision inventory**: list the choices with implementation latitude before implementing. Present each choice the design does not resolve to the user as named options before writing code. Do not pick a default for an unresolved choice. Record the user's choice as a `D-<PROJECT>-<NN>` decision in its owning file under `docs/design/` in the same change (DWG21, DWG28).
4. **Report deviations**: Do not introduce deviations from the spec or design. If you notice a pre-existing deviation outside your change, mention it briefly in one line but do not fix it unless asked.
5. **Keep docs in sync**: a change to spec-owned behavior updates the owning file in `docs/spec/`; a change to a design-owned decision, algorithm, or data flow updates its owning file in `docs/design/` in the same change (DWG28). A store schema change updates the owning `D-<PROJECT>-<NN>` decision and the store schema map in [docs/design/indexing.md](docs/design/indexing.md) in the same change (`scripts/check_store.py` enforces the mapping). An implementation-time choice outside the design MUST become a `D-<PROJECT>-<NN>` decision in the same change. An undocumented choice is drift. Parked ideas and open questions go to [docs/FOR_LATER.md](docs/FOR_LATER.md).
6. **Spec writing style**: when adding or editing text in `docs/spec/`, follow [docs/writing-guardrails.md](docs/writing-guardrails.md) (shared), [docs/spec-writing-guardrails.md](docs/spec-writing-guardrails.md), and [.spec-driven/profile.yaml](.spec-driven/profile.yaml) (testable single-keyword requirements, no hedging or vague words, each fact stated once, stable `REQ-<ASPECT>-<NN>` anchors per WG25). Do not rewrite untouched spec text.
7. **Design writing**: when adding or editing text in `docs/design/`, follow [docs/writing-guardrails.md](docs/writing-guardrails.md) (shared) and [docs/design-writing-guardrail.md](docs/design-writing-guardrail.md).
8. **Anchors are stable**: never renumber or reuse an `S-<ASPECT>-<NN>`, `REQ-<ASPECT>-<NN>`, or `D-<PROJECT>-<NN>` anchor. Every cited anchor must resolve.
9. **Spec and design file creation**: a new file in `docs/spec/` or `docs/design/` starts with `aspect: <ASPECT>` frontmatter and, for a spec file, a row in [docs/spec/Spec-Index.md](docs/spec/Spec-Index.md) before its first anchor. A design file declares the aspect of the spec file it realizes and gets a files row in [docs/design/Design-Index.md](docs/design/Design-Index.md). `<ASPECT>` matches `[A-Z][A-Z0-9]+`; `<PROJECT>` is `project_id` in [.spec-driven/profile.yaml](.spec-driven/profile.yaml) (WG25).
10. **Test first**: write the test before the implementation and watch it fail before making it pass. A test covering a requirement carries a `# tests: REQ-<ASPECT>-<NN>` comment directly above it and a `done` row in [docs/test-matrix.md](docs/test-matrix.md) (D-PHUSE-43; `scripts/check_drift.py` enforces both).

## Build and test

```bash
pip install -e ".[dev]"
pytest -q
```

`phuse setup` is the only command that accesses the network (model download); see `REQ-SCOPE-1`.
