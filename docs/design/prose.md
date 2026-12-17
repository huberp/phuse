# phuse — Design: Prose & Anchors

Design decisions for the S-PHUSE-09 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[README.md](README.md).

## D-PHUSE-17: Heading-based prose chunker

`spec/` and `docs/` Markdown is chunked at `##` and `###` headings; `#` starts
the document root chunk; text before the first heading forms its own chunk;
deeper levels stay in the body. Sections below 200 characters merge into their
parent chunk — the prose analog of the code preamble chunk; children of a
merged section re-attach to the nearest emitted ancestor, so `contains` edges
always point at real chunks. The chunk symbol is the heading path joined with
` :: `; the context carries the document title first; the embedding text
follows the same context-first order as code (D-PHUSE-03). No tree-sitter, no
fallback path — Markdown cannot fail to parse (REQ-PHUSE-35, REQ-PHUSE-36).

## D-PHUSE-18: Anchors as aliases

Anchors (`S-<NAME>-<NN>`, `REQ-<NAME>-<NN>`, `D-<NAME>-<NN>`) found in a
chunk's text are stored in a `chunk_aliases` table. `chunks_for_symbol` falls
back to the alias table when the exact symbol lookup misses, so
`phuse sym S-LANES-01`, `phuse sym REQ-LANES-03`, and `phuse sym D-LANES-14`
land on the chunk that cites or owns the anchor — including the
decision-index table, whose single chunk carries all `D-<NAME>-<NN>` anchors
it lists (REQ-PHUSE-37). The grammar is identifier-agnostic: `<NAME>` carries
the indexed repository's project identifier, so foreign repositories need no
configuration (REQ-PHUSE-37). The grammar over-approximates: tokens like
`D-HTML-5` in ordinary text also become aliases; the extra aliases cost table
size and a broader `phuse sym` hit surface, not correctness. The legacy short
form `D-<NN>` no longer produces an alias (REQ-PHUSE-37).
