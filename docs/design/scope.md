---
aspect: SCOPE
---

# phuse — Design: Scope

## D-PHUSE-1: Library layer without a service

`index_repo(store, embedder, repo)` and `search(store, embedder, query)` are
the two primary API entry points. The CLI consumes only this layer. A future
MCP server or hook adapter consumes the same library (REQ-SCOPE-3,
REQ-SCOPE-4). phuse runs fully locally; `phuse setup` is the only command
that touches the network (REQ-SCOPE-1).

## D-PHUSE-40: Drift gates for the matrix and the spec index

`scripts/check_drift.py` rejects a test-matrix row with status `todo` and
requires the `REQ-<ASPECT>-1 to N` range of each row in the Spec-Index section
table to equal the number of requirements the owning spec file defines. A
requirement without a test is `n/t` with a reason or a failing CI run; the
range cannot go stale silently (REQ-SCOPE-2). The markdown-link scan reads
repository files only: a dependency environment (`.venv`) and the exploratory
`science/` directory are excluded from the scan. Risk: a requirement added in a
change needs its test row in the same change; the test-first rule of
`AGENTS.md` already requires that order.

## D-PHUSE-41: Anchor references in code and tests resolve

`scripts/check_anchors.py` scans every text file under `src/`, `tests/`, and
`scripts/` for anchor tokens and fails on a token that no heading defines
(REQ-SCOPE-2). A line carrying `phuse-fixture`, and the lines between a
comment line `# phuse-fixture: begin` and a comment line
`# phuse-fixture: end`, are exempt: they hold deliberately fake anchors in
test inputs. The same filter (`numbered_lines` in
`scripts/spec_driven_profile.py`) feeds the `tests:` and `implements:` binding
scans of `check_drift.py` and `report_coverage.py`. Marker text outside a comment line never opens a block. Error
messages carry POSIX path separators, so diagnostics stay identical on every
platform. The
`tests:` comment form is required by D-PHUSE-43. The citation form
`implements: <anchors>` (code comment, D-PHUSE-44) binds code to requirements;
this decision recognizes any anchor mention in code and does not require the
form. Requiring it is parked in [FOR_LATER.md](../FOR_LATER.md).

## D-PHUSE-42: Ruff lint in CI

CI runs `ruff check .` with rule sets `E` and `F` and `E501` ignored
(REQ-SCOPE-2). Line length is not enforced because the code base already holds
long lines and a reflow would touch unrelated code. `ruff` is a `dev` extra.

## D-PHUSE-43: `tests:` comments bind tests to requirements

A test declares the requirements it covers in a comment directly above its
definition: `tests: REQ-<ASPECT>-<NN>, D-<PROJECT>-<NN>` after any comment opener
(`#`, `//`, `/*`, `*`), with decorator lines allowed between comment and
definition (REQ-SCOPE-2). The comment lists REQ and decision anchors,
comma-separated; a section anchor, free text, or a comment not directly above
a test definition fails `scripts/check_drift.py`. The check matches text; it
does not use the chunkers, so the Python chunker's treatment of `#` comments
(only docstrings attach) and the index stay unchanged. Which lines are test
definitions comes from the `test_definition` regex in
`.spec-driven/profile.yaml` (Python `def test_*`, GoogleTest `TEST`, `TEST_F`,
`TEST_P`, `TYPED_TEST` named `Suite.Case`). The drift check ties comments and
matrix both ways: every test a `done` row names carries a `tests:` comment
naming the row's REQ, and every REQ in a `tests:` comment has that test in
its `done` row. Decision anchors in `tests:` comments only have to resolve
(D-PHUSE-41). Matrix test names are still extracted as Python identifiers, so
the two-way check covers Python tests only until a C++ project needs matrix
names of the form `Suite.Case`. Risk: a comment above a Python test is not
indexed with the test chunk; its anchors reach queries as `tests` edges
(D-PHUSE-45).

## D-PHUSE-44: `implements:` comments and a non-failing coverage report

Code declares the requirements and decisions it realizes in a comment directly
above a definition: `implements: REQ-<ASPECT>-<NN>, D-<PROJECT>-<NN>` after any
comment opener (`#`, `//`, `/*`, `*`), decorator lines allowed between comment
and definition (REQ-SCOPE-2). An item may be a range
`REQ-<ASPECT>-<A> to REQ-<ASPECT>-<B>`. A citation inside a body, a module
docstring, or a constant moves to the comment above the enclosing definition;
the explanation stays as plain text. Citations inside the SQL schema strings of
`store.py` stay free-form: they are specific to SQLite and Python and are not
bound. Which lines are definitions comes from the `code_definition` regex in
`.spec-driven/profile.yaml` (Python `def`/`class`, C++ `struct`/`class` and
function-like lines). A multi-line decorator between comment and definition
breaks the binding; the comment then sits on a nearby definition.

`scripts/report_coverage.py` scans `src/` and `scripts/` and prints JSON: requirements
without an `implements:` citation (matrix rows with status `n/t` excluded),
decisions without one, and per definition each decision whose Design-Index
requirements the same definition does not also cite. It always exits 0: the
first version is a warning, and flipping it to a CI gate is a later change.
CI runs it as a step. Tests keep their own form (D-PHUSE-43).

## D-PHUSE-48: Design guardrail lint in the anchor check

`scripts/check_anchors.py` also enforces the Appendix A rules of
`docs/design-writing-guardrail.md` (REQ-SCOPE-2). Errors: a design file
aspect without a spec file of the same aspect (D-PHUSE-60 adds the
Design-Index section match); in a decision that has a
`Serves:` line, a missing or misordered field, a `Serves:` anchor that does
not resolve to a requirement, or an invalid `Status:`. Warnings (exit code 0):
a requirement that no design text references (ranges such as
`REQ-X-1 to REQ-X-4` count), a design file over 200 lines, and a banned
word or Latin abbreviation in a decision that has a `Serves:` line. Risk:
the roughly 40 existing decisions have no `Serves:` line; opt-in by that line
keeps them out of the field check until they are edited.

## D-PHUSE-49: Guardrail rule identifiers are file-scoped and gapless

Serves: REQ-SCOPE-2
Decision: Each guardrail file numbers its rules `WG<NN>`, `SWG<NN>`, or `DWG<NN>` from 1 without gap, one rule per line, and `scripts/check_anchors.py` enforces it and resolves every cited rule identifier.
Risk: a rule identifier that means different rules in different files, or a citation that no longer resolves, lets the guardrails drift unnoticed.
Constraint: an identifier is never renumbered or reused; a new rule takes the next unused number in its file; the number order does not follow the heading order after the first addition.
RejectedAlternatives: keep `G<module>.<n>` identifiers (rejected: the shared and spec files would share one numbering space and leave gaps); prefix per file with module dots (rejected: more text to keep consistent).

## D-PHUSE-50: Time budgets are verified by benchmark tests

Serves: REQ-CHUNKING-14, REQ-QUERY-10
Decision: `tests/test_performance.py` measures each time budget as the median of 3 calls and fails when the median exceeds the bound.
Risk: a timing test that depends on the machine fails without a defect, or a budget that nobody measures erodes unnoticed.
Constraint: the chunking workload is a generated file of 0.9 MB to 1 MB made by repeating one C++ or Python unit; the query workload is 50,000 generated chunks in one store with random unit vectors; the query test uses the deterministic hash embedder, so the embedder load and the model inference are outside the measured call; the bounds are at least 3 times the measured median on the development machine.
RejectedAlternatives: best of 3 calls (rejected: hides a slow typical call); an opt-in benchmark marker outside CI (rejected: the budget would not gate changes); the ONNX embedder in the query test (rejected: CI has no model download, REQ-SCOPE-1).

## D-PHUSE-51: Glossary lint in the anchor check

Serves: REQ-SCOPE-2
Decision: `scripts/check_anchors.py` rejects a `docs/spec/Glossary.md` row with a duplicate term, a term out of alphabetical order, or a `Defined in` cell without a defined anchor.
Risk: a glossary that lists a term twice or points at a removed anchor misleads readers and lets the ubiquitous language drift from the spec.
Constraint: the check reads table rows of three cells; the existing reference check already resolves every anchor token in the file, so a renamed or removed anchor fails there.
RejectedAlternatives: no check, review only (rejected: the glossary changes with every new term); a check that every term occurs in the spec text (rejected: terms appear in inflected forms, so it needs a stemmer).

## D-PHUSE-52: Optional contract field in decisions

Serves: REQ-SCOPE-2
Decision: A decision that defines a component boundary MAY carry a `Contract:` field of `pre:`, `post:` and `inv:` clauses, and `scripts/check_anchors.py` checks its position and its clause prefix.
Risk: a boundary guarantee that stays implicit in prose is read differently by caller and callee, and the two drift apart without a failing check.
Constraint: `Contract:` sits between `Constraint:` and `RejectedAlternatives:` and starts with `pre:`, `post:` or `inv:`; the check does not judge clause content, and review does (DWG51).
RejectedAlternatives: a mandatory field on every decision (rejected: most decisions have no boundary); a separate contracts file (rejected: it would restate the decision and split one fact across two files).

## D-PHUSE-57: Shared settings for spec-driven checks

Serves: REQ-SCOPE-2
Decision: `scripts/spec_driven_common.py` owns project-neutral paths, scan rules, guardrail settings and shared grammar for the anchor, drift, store and coverage scripts.
Risk: Separate copies let one script miss a file or interpret an anchor differently after a change.
Constraint: Each script MUST use the shared definitions for its own scan scope. Project-specific values and regular expressions unique to one checker stay outside the shared module.
RejectedAlternatives: Put the settings in `scripts/spec_driven_profile.py` (rejected: mixes shared conventions with project settings); add profile keys (rejected: makes fixed conventions configurable).

## D-PHUSE-60: Frontmatter aspect and derived decision prefix

Serves: REQ-SCOPE-2
Decision: Spec and design files declare `aspect: <ASPECT>` frontmatter; `S` and `REQ` anchors use the aspect, and the decision prefix `D-<PROJECT>` derives from `project_id` in `.spec-driven/profile.yaml`. `scripts/check_anchors.py` reports a design file whose aspect differs from the aspect of the spec section in its Design-Index files row, or that has no files row. Design files carry no per-file anchor-format paragraph; the Design-Index and WG25 state the format once.
Risk: The former `slug` key meant the anchor name in spec files and an unused label in design files; a separate `decision_anchor` profile key could drift from `project_id`; a design file with a wrong slug passed every check.
Constraint: Decision numbers stay global across aspects; the aspect identifies the owning file, and a decision MAY serve requirements of other aspects. The files-row check runs only when `docs/design/Design-Index.md` exists.
RejectedAlternatives: A `section: S-<ASPECT>-1` key in design files (rejected: two frontmatter keys for one concept); redefine `slug` per file kind (rejected: keeps two meanings for one word); no design frontmatter (rejected: loses the file-level binding to the spec); aspect-scoped decision anchors (rejected: renumbers 59 anchors and breaks cross-aspect decisions).
