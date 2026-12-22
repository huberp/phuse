# Writing Guardrails

**Status:** active. Applies to **new and edited** text in `docs/spec/` and `docs/design/`. Existing text is not rewritten retroactively; adopt the rules when a section is touched.

The shared rules for identity, language, and references. [spec-writing-guardrails.md](spec-writing-guardrails.md) adds the rules for specs and [design-writing-guardrail.md](design-writing-guardrail.md) adds the rules for designs. Rule identifiers `G<module>.<n>` are stable and are cited from both documents, from `scripts/check_anchors.py`, and from `AGENTS.md`. Where a rule here conflicts with the adoption notes below, the notes win.

This document uses RFC 2119 keywords. MUST, MUST NOT, SHOULD, and MAY are normative. A document uses these keywords for requirements and constraints only.

## Adoption in phuse

| Rule group | Adoption |
| --- | --- |
| G1.2–G1.6, G2.4, G3.3–G3.14, G6 | **Adopted** for new and edited text. |
| G1.1 | **Adopted with a change**: only self-invented abbreviations and acronyms are banned (see G1.1). |
| G2.3 | **Adopted** as a guideline (about 200 lines per file; split longer concerns). |
| G3.1, G3.2 | **Relaxed**: prefer one fact per sentence and 25 words or fewer in new text; no retroactive rewrite. |
| G6.3 anchor format | Adapted: all anchors share the `<KIND>-<NAME>-<NN>` grammar — `S-<SLUG>-<NN>` for sections (slug = frontmatter), `REQ-<SLUG>-<NN>` for requirements, and a project-specific decision anchor. An anchor is the heading prefix (`## S-<SLUG>-<NN>: Title`); renaming the title does not touch the anchor. Never renumber or reuse an anchor. Enforced by `scripts/check_anchors.py` (CI). |

## Module G1: Identity

G1.1: A named thing MUST have a speaking name. A speaking name uses CamelCase. A name MUST NOT use a self-invented abbreviation or acronym. Widely known industry terms and acronyms MAY be used as they are, for example `MIDI`, `VST3`, `BPM`, `PPQ`, `DAW`, `UI`, `CPU`. Anchor tokens (`S-<SLUG>-<NN>`, `REQ-<SLUG>-<NN>`, `D-PHUSE-<NN>`) are allowed. For phuse, widely known acronyms include for example `ONNX`, `SQLite`, `FTS5`, `CLI`, `JSON`.
G1.2: A named thing MUST be defined exactly once. The definition is the single source of truth.
G1.3: A document MUST NOT use a synonym for a named thing. A document MUST NOT use a pronoun that refers to a named thing across a sentence boundary.
G1.4: A named thing MUST be defined before or at first use. A use of an undefined name is a document error.
G1.5: A glossary SHOULD list every named thing with a link to its definition.
G1.6: A name MUST be singular. A name MUST NOT collide with another name.

## Module G2: Structure (shared rules)

G2.3: A document SHOULD stay within 200 lines. A longer concern SHOULD be split into modules.
G2.4: A document MUST state each fact exactly once. A document references a fact by name. A document MUST NOT restate a fact from another spec.

## Module G3: Language

G3.1: A sentence states one fact. A sentence MUST NOT join two independent facts with "and". A sentence MAY use "and" inside a list.
G3.2: A document uses simple English. A sentence SHOULD stay within 25 words.
G3.3: A document uses present tense and active voice.
G3.4: A requirement MUST be testable. A statement without an observable outcome is not a requirement.
G3.5: A document MUST NOT contain anecdotal evidence. A document MAY state rationale, marked with "Rationale:".
G3.6: A document MUST NOT use hedging words. Banned words: "might", "maybe", "probably", "somehow", "etc.", "thing", "stuff".
G3.7: A document defines a term before it uses the term.
G3.8: A document marks a literal, an identifier, an anchor, and a format with code style (backticks).
G3.9: A document states a quantity as a number with a unit. A date uses ISO 8601.
G3.10: A prohibition uses MUST NOT. A document MUST NOT use double negation or a soft prohibition. Banned forms: "should avoid", "it is not allowed", "cannot be".
G3.11: A document MUST NOT use Latin abbreviations. Banned forms: "e.g.", "i.e.", "etc.", "vs.". Use "for example", "that is", "and so on", "in contrast to". (Industry acronyms are governed by G1.1, not by this rule.)
G3.12: An example is non-normative. An example MUST be marked with "Example:". An example MUST NOT use an RFC 2119 keyword.
G3.13: A document quantifies. Banned vague words: "some", "several", "few", "many", "fast", "slow", "large", "small", "user-friendly", "efficient".
G3.14: A document uses the lowercase words "may" and "should" only outside requirements. The RFC 2119 keywords are uppercase.

## Module G6: References

G6.1: An anchor is a stable identifier created with the element. An anchor MUST NOT be renamed or reused. A rename of a named thing changes the speaking name, not the anchor.
G6.2: Sections, requirements, definitions and open questions carry anchors. A reference to an unanchored sentence is a document error; promote the fact to a requirement or a definition.
G6.3: All anchors share the grammar `<KIND>-<NAME>-<NN>` with `<KIND>` one of `S`, `REQ`, `D` and `<NAME>` matching `[A-Z][A-Z0-9]+`. A section or requirement anchor uses the owning spec file's frontmatter slug (G6.7) as `<NAME>`. A decision anchor uses the project identifier as `<NAME>`. `<NN>` is an unpadded decimal serial assigned once in document order; it is never a function of position and is never renumbered.
G6.4: A reference states an anchor and a document name, for example "see `REQ-<SLUG>-<NN>` in `<file>.md`". A reference MUST NOT use a paragraph, line, or page number.
G6.5: A reference MUST resolve to an existing anchor. A dangling reference is a document error. Every anchor token in a scanned document is a reference; there is no foreign-identifier exemption.
G6.6: A superseded document MUST forward its anchors to the successor.
G6.7: A spec file or a design file declares its slug as frontmatter (`slug: <SLUG>`) before any content. An `S` or `REQ` definition in a document file MUST use this slug. A design file uses the slug of the spec file with the same aspect; its `D` definitions are not slug-bound (a decision anchor uses the project identifier). A file without a frontmatter slug MUST NOT define `S`, `REQ`, or `D` anchors.
G6.8: `S` and `REQ` definitions exist only in `docs/spec/*.md`. Other documents reference them and never define them. Architecture documents carry no formal `S` anchors; a reference to architecture states file and heading.

## Appendix A: Lintable Rules

| Rule | Check | Severity |
| --- | --- | --- |
| G1.4, G1.6 | Name resolution against glossary | error |
| G3.1 | "and" outside a list | warning |
| G3.2 | Word count per sentence | warning |
| G3.6 | Banned word list | error |
| G3.8 | Backticks around identifiers and formats | warning |
| G3.9 | Number-with-unit regex, ISO 8601 date regex | error |
| G3.11 | Latin abbreviation list | error |
| G3.12 | Example marker present when "Example" appears | warning |
| G3.13 | Vague word list | warning |
| G3.14 | Lowercase "may"/"should" in requirements | warning |
| G6.3 | Anchor format regex | error |
| G6.5 | Reference resolution against anchor registry | error |
| G6.7 | Frontmatter slug presence and definition-slug match | error |
| G6.8 | Definition file restriction for `S` and `REQ` | error |

Human review only: G1.1, G1.2, G1.5, G2.4, G3.4, G3.5, G3.10, G6.1, G6.2, and G6.6.

The anchor check `scripts/check_anchors.py` runs in CI and enforces G6.3 (anchor format), G1.6/G6.1 (uniqueness), G6.5 (reference resolution, also for anchors cited in `src/`, `tests/`, and `scripts/`, D-PHUSE-41), G6.7 (frontmatter slug binding), and G6.8 (definition file restriction) for the `S-<SLUG>-<NN>`, `REQ-<SLUG>-<NN>`, and `D-PHUSE-<NN>` anchors. The remaining lintable rules have no linter yet.
