---
slug: PROSE
---

# phuse — Design: Prose & Anchors

Design decisions for the S-PROSE-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-17: Heading-based prose chunker

`spec/` and `docs/` Markdown is chunked at `##` and `###` headings; `#` starts
the document root chunk; text before the first heading forms its own chunk;
deeper levels stay in the body. Sections below 200 characters merge into their
parent chunk unless their heading carries an anchor (D-PHUSE-39) — the prose
analog of the code preamble chunk; children of a merged section re-attach to
the nearest emitted ancestor, so `contains` edges always point at real
chunks. The chunk symbol is the heading path joined with ` :: `; the context
carries the document title first; the embedding text follows the same
context-first order as code (D-PHUSE-3). No tree-sitter, no fallback path —
Markdown cannot fail to parse (REQ-PROSE-1, REQ-PROSE-2).

## D-PHUSE-18: Anchors as aliases

Serves: `REQ-PROSE-3`
Decision: `phuse sym` uses a prose anchor alias as a fallback when exact symbol lookup misses.
Risk: Propagating aliases from separately emitted child chunks creates matches on chunks that do not contain the anchor.
Constraint: An alias MUST occur in the chunk's own text, including sections merged into the chunk.
RejectedAlternatives: Definition-only aliases discard useful mentions from symbol lookup.

Anchors (`S-<NAME>-<NN>`, `REQ-<NAME>-<NN>`, `D-<NAME>-<NN>`) found in a
chunk's text are stored in a `chunk_aliases` table. `chunks_for_symbol` falls
back to the alias table when the exact symbol lookup misses, so
`phuse sym S-<NAME>-1`, `phuse sym REQ-<NAME>-3`, and `phuse sym D-<NAME>-14`
land on the chunk that cites or owns the anchor — including the
decision-index table, whose single chunk carries all `D-<NAME>-<NN>` anchors
it lists (REQ-PROSE-3). Aliases are drawn only from the chunk's own text,
including the sections merged into it; anchors of child sections emitted as
their own chunks are never propagated to ancestor chunks, so a chunk never
matches an anchor its text does not contain. The grammar is
identifier-agnostic: `<NAME>` carries the indexed repository's slugs and
project identifier, so foreign
repositories need no configuration (REQ-PROSE-3). The grammar over-approximates: tokens like
`D-HTML-5` in ordinary text also become aliases; the extra aliases cost table
size and a broader `phuse sym` hit surface, not correctness. The legacy short
form `D-<NN>` no longer produces an alias (REQ-PROSE-3).
Citation edges use the separate resolver in [relationships.md](relationships.md)
(`D-PHUSE-45`).

## D-PHUSE-39: Anchor-heading sections stand alone

A prose section whose heading contains an anchor is always emitted as its own
chunk; the 200-character merge applies only to sections without an anchor in
their heading (REQ-PROSE-2). Risk addressed: anchor identity depended on
section length, so sibling requirements were addressable as chunk symbols or
not by an arbitrary cutoff. Context-first embedding text (D-PHUSE-3) already
carries the full ancestor path into a short standalone chunk, so standing
alone removes no embedding context.
