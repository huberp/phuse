---
slug: SCOPE
---

# phuse — Design: Scope

Design decisions for the S-SCOPE-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-1: Library layer without a service

`index_repo(store, embedder, repo)` and `search(store, embedder, query)` are
the two primary API entry points. The CLI consumes only this layer. A future
MCP server or hook adapter consumes the same library (REQ-SCOPE-3,
REQ-SCOPE-4). phuse runs fully locally; `phuse setup` is the only command
that touches the network (REQ-SCOPE-1).

## D-PHUSE-40: Drift gates for the matrix and the spec index

`scripts/check_drift.py` rejects a test-matrix row with status `todo` and
requires the `REQ-<SLUG>-1 to N` range of each row in the Spec-Index section
table to equal the number of requirements the owning spec file defines. A
requirement without a test is `n/t` with a reason or a failing CI run; the
range cannot go stale silently (REQ-SCOPE-2). Risk: a requirement added in a
change needs its test row in the same change; the test-first rule of
`AGENTS.md` already requires that order.

## D-PHUSE-41: Anchor references in code and tests resolve

`scripts/check_anchors.py` scans every text file under `src/`, `tests/`, and
`scripts/` for anchor tokens and fails on a token that no heading defines
(REQ-SCOPE-2). A line carrying `phuse-fixture`, and the lines between a
comment line `# phuse-fixture: begin` and a comment line
`# phuse-fixture: end`, are exempt: they hold deliberately fake anchors in
test inputs. Marker text outside a comment line never opens a block. The
citation forms `implements: <anchors>` (code comment) and `tests: <anchors>`
(test comment) are the intended syntax for binding code and tests to
requirements; this decision recognizes any mention and does not require the
forms. Requiring them is parked in [FOR_LATER.md](../FOR_LATER.md).

## D-PHUSE-42: Ruff lint in CI

CI runs `ruff check .` with rule sets `E` and `F` and `E501` ignored
(REQ-SCOPE-2). Line length is not enforced because the code base already holds
long lines and a reflow would touch unrelated code. `ruff` is a `dev` extra.
