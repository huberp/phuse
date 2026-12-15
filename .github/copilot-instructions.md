# Copilot Instructions for phuse

Local-only semantic code search prototype (Python, tree-sitter chunking, ONNX embeddings, SQLite + FTS5).

## Rules for every change

1. **Spec first**: [docs/SPEC.md](../docs/SPEC.md) is the source of truth for behavior (cited as `S-PHUSE-NN`, `REQ-PHUSE-NN`). It wins over every other document. Stop and ask the user when the spec and design give no answer and the choice affects observable CLI behavior, the index format, or a module boundary. Do not resolve an unresolved question through an unstated assumption, default, or behavior (DWG3.2–DWG3.4). Choices with no observable or interface impact (internal data structures, private helper names, local algorithms) are yours to make; note them in one line in your summary.
2. **Design second**: implementation follows [docs/DESIGN.md](../docs/DESIGN.md) (decisions `D-PHUSE-NN`); each decision names the requirements it serves. The spec takes precedence when a design conflicts with specified behavior; reconcile the design with the spec before implementation proceeds (DWG3.5–DWG3.6).
3. **Report deviations**: Do not introduce deviations from the spec or design. If you notice a pre-existing deviation outside your change, mention it briefly in one line but do not fix it unless asked.
4. **Keep docs in sync**: a change to spec-owned behavior updates `docs/SPEC.md`; a change to a design-owned decision, algorithm, or data flow updates `docs/DESIGN.md` in the same change (DWG5.1). Parked ideas and open questions go to [docs/FOR_LATER.md](../docs/FOR_LATER.md).
5. **Spec writing style**: when adding or editing text in `docs/SPEC.md`, follow [docs/spec-writing-guardrails.md](../docs/spec-writing-guardrails.md) (testable single-keyword requirements, no hedging or vague words, each fact stated once, stable `REQ-PHUSE-NN` anchors). Do not rewrite untouched spec text.
6. **Design writing**: when adding or editing text in `docs/DESIGN.md`, follow [docs/design-writing-guardrail.md](../docs/design-writing-guardrail.md).
7. **Anchors are stable**: never renumber or reuse an `S-PHUSE-NN`, `REQ-PHUSE-NN`, or `D-PHUSE-NN` anchor. Every cited anchor must resolve.

## Build and test

```bash
pip install -e ".[dev]"
pytest -q
```

`phuse setup` is the only command that accesses the network (model download); see `REQ-PHUSE-01`.
