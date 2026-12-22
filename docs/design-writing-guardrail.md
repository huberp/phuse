# Design Writing Guardrail

## Scope and adoption in phuse

This guardrail applies to the design documents `docs/design/*.md`.
Its rules apply to new and edited design text. Existing text does not require a retroactive rewrite.
The specification owns behavior. The design document owns architecture.
The shared rules for identity, language, structure, and references are in [writing-guardrails.md](writing-guardrails.md) (G1, G2.3, G2.4, G3, G6); this document adds the design-specific rules and does not restate them.

## Purpose

Design guides human and AI implementers from specification to implementation.
It states the constraints needed to manage risk without prescribing incidental code.
It makes specification concepts discoverable in the design document.

## Vocabulary

**Implementation latitude** is a choice left to the implementer within stated specification and design constraints.

**Unresolved question** is a decision needed to establish required behavior or design constraints that the governing documents do not resolve.

## Module DWG1: Detail

DWG1.1: A design states component responsibilities, boundaries, relationships, and required data or control flow.
DWG1.2: A design states detail needed to remove a named risk to correctness, spec conformance, thread safety, state compatibility, or rework.
DWG1.3: A design states the invariant or constraint that addresses each named risk.
DWG1.4: A design leaves implementation mechanics open when they do not affect a requirement or design constraint.
DWG1.5: A design states implementation latitude and its constraints.
DWG1.6: A design uses a code-level blueprint only when its detail removes a named risk.

## Module DWG2: Traceability

DWG2.1: A design uses the specification's name for each concept that affects the architecture.
DWG2.2: Each named spec concept maps to a design section or module by name or explicit reference.
DWG2.3: A design names each component that realizes a concept when the implementation uses multiple components.
DWG2.4: A reference to a spec states its name and `S-<SLUG>-<NN>` or `REQ-<SLUG>-<NN>` anchor.
DWG2.5: A design does not restate specification-owned requirements or code-owned declarations.
DWG2.6: Each cited anchor resolves to an existing section or requirement.
DWG2.7: A design file declares the frontmatter slug of the spec file for the same aspect, and the `Serves:` field of a decision names each requirement the decision realizes.
DWG2.8: A requirement that the architecture realizes MUST be named in the `Serves:` field or the Design-Index row of at least one decision.

## Module DWG3: Clarification

DWG3.1: An implementation choice conforms to the specification and design constraints.
DWG3.2: An author stops and asks the user for clarification before proceeding when an unresolved question affects the design.
DWG3.3: An implementer stops and asks the user for clarification before proceeding when an unresolved question affects the implementation.
DWG3.4: No author or implementer resolves an unresolved question through an unstated assumption, default, or behavior.
DWG3.5: The specification takes precedence when a design conflicts with specified behavior.
DWG3.6: The design is reconciled with the specification before implementation proceeds.
DWG3.7: A resolution is recorded in its owning document; other documents reference it.
DWG3.8: An implementer presents each unresolved implementation choice to the user as named options before implementing.

## Module DWG4: Code Examples

DWG4.1: Each code example has one label immediately before it: `Illustrative sketch`, `Design blueprint`, or `Source excerpt`.
DWG4.2: An illustrative sketch describes an idea and does not define a required API.
DWG4.3: A design blueprint states its required constraint, named risk, and relevant spec or design anchor.
DWG4.4: A source excerpt links to existing code and does not duplicate declarations or constants.
DWG4.5: Exact code declarations remain owned by source files.

## Module DWG5: Maintenance and Review

DWG5.1: A change to a design-owned responsibility, boundary, interface intent, algorithm, or data flow updates the design in the same change.
DWG5.2: A refactor that preserves the design does not add implementation details to the design document.
DWG5.3: A design document appears in `docs/design/Design-Index.md`; the index row names the file's aspect.
DWG5.4: A design review checks traceability, conflicts, unresolved questions, risk-based detail, and code-block labels.
DWG5.5: A design review verifies that every implemented choice outside the design resolves to a `D-PHUSE-NN` decision. An undocumented choice is drift.

## Module DWG6: References

DWG6.1: A `DWGx.y` identifier anchors one rule. An identifier is never renumbered or reused.

## Module DWG7: Dependencies

DWG7.1: A dependency selection conforms to the specification and the design constraints of the feature that requires it.
DWG7.2: A dependency version whose behavior contradicts the specification of record or a design decision is drift; the contradiction may come from version, configuration, or API shape.
DWG7.3: The change that introduces or bumps a pinned dependency states the evidence that the selected version implements the required behavior.

## Module DWG8: Decisions

DWG8.1: A new or edited `D-PHUSE-NN` decision body has the labelled fields `Serves:`, `Decision:`, `Risk:`, `Constraint:`, `Alternatives:`, and, when the status is not `active`, `Status:`, each on its own line in that order.
DWG8.2: `Serves:` lists the `REQ-<SLUG>-<NN>` anchors the decision realizes; each anchor resolves and matches the Design-Index row.
DWG8.3: `Decision:` states the chosen approach in one sentence.
DWG8.4: `Risk:` names the risk the decision removes (DWG1.2); `Constraint:` states the invariant that addresses it (DWG1.3). A decision without a named risk states `Risk: none` and needs no `Constraint:` value.
DWG8.5: `Alternatives:` lists rejected options with one reason each, or states `none considered`.
DWG8.6: `Status:` is `draft`, `active`, or `superseded`; a `superseded` decision names its successor anchor. An absent `Status:` means `active`.

## Module DWG9: Language

DWG9.1: New and edited design text follows G3.3, G3.6, G3.10, G3.11, G3.13, and G3.14 of [writing-guardrails.md](writing-guardrails.md).
DWG9.2: A design constraint uses one uppercase RFC 2119 keyword (`MUST`, `MUST NOT`, `SHOULD`, `MAY`); explanation outside a constraint uses none.
DWG9.3: Rationale is marked with "Rationale:" and an example with "Example:"; an example uses no RFC 2119 keyword (G3.5, G3.12).
DWG9.4: A design uses one name for each component or concept and does not use a synonym for it (G1.3).

## Module DWG10: Structure

DWG10.1: A design file SHOULD stay within 200 lines; a longer aspect is split into modules (G2.3).
DWG10.2: A design fact is stated once, in its owning decision; other design text references the decision anchor and does not restate the fact (G2.4).
DWG10.3: A superseded decision keeps its anchor and its heading, and its `Status:` names the successor (DWG8.6; G6.6).

## Appendix A: Lintable Rules

| Rule | Check | Severity |
| --- | --- | --- |
| DWG2.4, DWG2.6 | Anchor format and reference resolution | error |
| DWG2.7 | Design file slug equals a spec file slug | error |
| DWG2.8 | Requirement without a design reference | warning |
| DWG8.1 | Field presence and order, in a decision that has a `Serves:` line | error |
| DWG8.2 | Every `Serves:` anchor resolves to a requirement | error |
| DWG8.6 | `Status:` value; a `superseded` value names a decision anchor | error |
| DWG9.1 | Banned words (G3.6) and Latin abbreviations (G3.11), in a decision that has a `Serves:` line | warning |
| DWG10.1 | Line count per design file | warning |

Human review only: all other rules.

## Enforcement

Design-writing rules without an Appendix A entry require review.
`scripts/check_anchors.py` enforces the Appendix A rules in CI (D-PHUSE-48). Errors exit with code 2; warnings print and do not fail.
