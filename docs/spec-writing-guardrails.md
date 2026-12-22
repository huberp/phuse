# Spec Writing Guardrails

**Status:** active. Applies to **new and edited** spec text in `docs/spec/`. Existing text is not rewritten retroactively; adopt the rules when a section is touched.

## Scope and adoption in phuse

The spec ([docs/spec/](spec/Spec-Index.md)) stays the source of truth. These guardrails govern *writing style* only.

| Rule group | Adoption |
| --- | --- |
| G2.1, G2.1a | **Not required.** The spec keeps the existing section layout (`## S-<SLUG>-<NN>: Title`, `### REQ-<SLUG>-<NN>: Title`). |
| G5.1, G5.2 | **Partially adopted**: no glossary exists; [docs/spec/Spec-Index.md](spec/Spec-Index.md) is the section index. |
| G4.3 | **Adopted**: link the verifying test in [docs/test-matrix.md](test-matrix.md). |

Everything below is the rule text. The shared rules G1, G2.3, G2.4, G3, and G6 live in [writing-guardrails.md](writing-guardrails.md) and apply to every spec. Where a rule conflicts with the table above, the table wins.

## Purpose

A guardrail is a rule that constrains how a spec states facts. A spec defines one concern. The goal is a spec set that supports indexing, cross-referencing, dependency extraction, and token efficiency.

## Vocabulary

Every spec uses only these relation verbs.

- `is` : defines an entity.
- `is responsible for` : states the duty of an entity.
- `consists of` : states composition. The right side names entities only.
- `depends on` : states a dependency on a named entity.
- `calls` : states that an entity invokes another entity.
- `notifies` : states that an entity sends events to another entity.
- `relates to` : states any other relation.

A spec describes functionality. A spec MUST NOT describe implementation details. A design is derived from a spec; implementation concerns belong in the design ([docs/design/](design/Design-Index.md)).

This document uses the RFC 2119 keywords as defined in [writing-guardrails.md](writing-guardrails.md).

## Module G2: Structure

G2.1: A spec covers one concern. (The section template `purpose`, `definitions`, `requirements`, `interfaces`, `dependencies`, `status` is optional here.)
G2.2: A spec MUST state a `status` when it is not `active`. A status is one of `draft`, `active`, `superseded`. A `superseded` spec names its successor.
G2.5: A definition reads: "A `<name>` is `<a>`. It is responsible for `<duty>`. It consists of `<a>`, `<b>`, `<c>`. It relates to `<m>`."
G2.6: A definition in `consists of` names entities only. The details of a component belong in the definition of the component.
G2.7: A dependency reads: "`<name>` depends on `<name>` because `<one fact>`."

## Module G4: Requirements

G4.1: A requirement uses one RFC 2119 keyword. A requirement states who MUST do what.
G4.2: A requirement MUST NOT be compound. A sentence with two RFC 2119 keywords states two requirements and MUST be split.
G4.3: A requirement SHOULD be verifiable by a test, a lint rule, or a named reviewer check. Link the verifying test in `docs/test-matrix.md`.

## Module G5: Process

G5.1: A spec change that adds or renames a named thing MUST update the glossary (if present) in the same change.
G5.2: `spec/Spec-Index.md` MUST list every spec file.
G5.3: A review of a spec checks completeness, testability, and conformity with G1 to G6.
G5.4: A violated rule MUST be fixed or recorded as an accepted exception in the spec's status.
G5.5: This document SHOULD be revised after every ten new specs. The revision removes rules that add no value.
G5.6: A requirement or value stated in the spec MUST NOT be restated in another document. Other documents reference its anchor.

## Appendix A: Lintable Rules

| Rule | Check | Severity |
| --- | --- | --- |
| G4.2 | More than one RFC 2119 keyword per sentence | warning |

Human review only: G2.5, G2.7, G4.1, G4.3, and all of G5.
The shared lintable rules are in [writing-guardrails.md](writing-guardrails.md).
