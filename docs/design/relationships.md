---
slug: RELATIONSHIPS
---

# phuse — Design: Relationships

Design decisions for the S-RELATIONSHIPS-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-13: Graph expansion instead of relationship chunks

Edges are produced in the same parse run as the chunks (cheap):
`base_class_clause` → `inherits`, field types → `has-a`, `type_identifier` in
the function body → `uses`, `call_expression` → `calls`. Targets are resolved
against the set of known class names (unambiguous → canonical symbol;
otherwise raw text). A qualified type name (`audio::Lane`, a leading `::`
dropped) is extracted whole and matches a known symbol exactly; an unqualified
name matching several classes keeps its raw text. At query time: one hop in both directions, neighbors with
score × 0.5, marked via `via` — the user sees why a hit is listed.
Relationships are deliberately not indexed as their own embedding chunks:
they bloat the index and displace real code hits; the precise relationship
semantics come from the graph (REQ-RELATIONSHIPS-1 to REQ-RELATIONSHIPS-4).

## D-PHUSE-20: Heading hierarchy as `contains` edges

Every emitted prose section gets a `contains` edge from its nearest emitted
ancestor section, stored in the existing `edges` table. Graph expansion
treats `contains` like `inherits` or `calls`: a hit on a section pulls its
subsections in at score × 0.5 with `via` provenance. This decision only covers
structure internal to the documents (REQ-RELATIONSHIPS-5); the code↔spec
cross-link is D-PHUSE-45.

## D-PHUSE-22: Edges carry their source file

The `edges` table stores the file each edge was extracted from, and
`replace_file` deletes that file's old edges before inserting the new ones.
Without this, renamed or refactored symbols left stale edges behind: symbols
that no chunk carried anymore, which surfaced as external-external node pairs
in the GraphML export and as dead expansion targets in queries — silently
wrong data, found by the `--kind spec` export containing external nodes that
must not exist (REQ-RELATIONSHIPS-6). Legacy databases without the `path` column are
migrated by dropping the `edges` table; one `phuse index --full` run rebuilds
it. Generated `serves` edges carry the Design-Index path (D-PHUSE-58).

## D-PHUSE-45: Citation comments become code-to-spec edges

Serves: `REQ-RELATIONSHIPS-7`, `REQ-RELATIONSHIPS-8`, `REQ-GRAPHEXPORT-6`, `REQ-CHUNKING-13`
Decision: `Store` resolves the anchor strings in stored citation edges at read time using indexed prose headings.
Risk: An earlier mention or a duplicate definition can route a citation to the wrong chunk.
Constraint: Query expansion and GraphML export MUST share the store's anchor resolver `Store.anchor_definition_id`.
RejectedAlternatives: First alias match routes citations to mentions; lowest-id definition hides ambiguity; a dedicated table duplicates heading data.

The indexer uses `phuse.citations` to scan `implements:` (D-PHUSE-44) and
`tests:` (D-PHUSE-43) comments. The innermost chunk containing the definition
line below the comment owns the edge. The scanner expands anchor ranges and
applies the fixture filter of D-PHUSE-41: it skips every line carrying
`phuse-fixture` and every line inside a fixture block, and only a comment line
opens or closes a block. A comment line starts with the citation comment
prefixes (`#`, `//`, `/*`, `*`), so C++ sources mark blocks with `//`.

The resolver uses `chunk_aliases` to select candidates, then checks the
chunk's own heading signature (D-PHUSE-17) and repository-relative path.
Reverse expansion checks the hit's chunk id against the resolved target id
before following incoming citation edges. The resolver needs no schema change
or reindex and leaves symbol lookup (D-PHUSE-18) unchanged. Unresolved edges
remain in storage for resolution if the indexed definitions change.

Citations never reach the embedding or the full-text index: anchors would pull
a chunk's vector towards its requirement and away from what the code does, and
would make `phuse q chunk` rank by citations. The Python chunker already drops
`#` comments (REQ-CHUNKING-9). The C++ chunker removes citation lines from the
doc comment and keeps the explanatory lines (REQ-CHUNKING-13), so existing
indexes need no rebuild. A citation comment inside a C++ class body stays in
that class chunk's text, as any body comment does.

## D-PHUSE-58: Design-Index rows become `serves` edges

Serves: `REQ-RELATIONSHIPS-9`, `REQ-RELATIONSHIPS-6`, `REQ-GRAPHEXPORT-6`
Decision: The indexer turns each decision row of `docs/design/Design-Index.md` into `serves` edges between anchor strings, owned by that file and resolved at read time by the D-PHUSE-45 resolver.
Risk: A mapping inferred from anchor mentions or a resolver of its own would link decisions to index rows and drift from citation resolution.
Constraint: Only decision rows of `docs/design/Design-Index.md` produce `serves` edges, and both endpoints MUST resolve through `Store.anchor_definition_id`.
RejectedAlternatives: The `Serves:` field of each decision (rejected: older decisions have none); a separate mapping table (rejected: the `edges` table holds anchor endpoints already); mentions as endpoints (rejected: the Design-Index would become a hub).

`phuse.citations.serves_edges` reads the rows while the indexer indexes
`docs/design/Design-Index.md`; the prose chunker stays unchanged. A row
whose first cell is one `D-` anchor is a decision row. The last cell is split at
unescaped `|` characters, so a summary cell with `\|` does not shift it, and its
`REQ-` anchors and same-slug ranges expand with the citation range rule. Other
anchors in the cell yield no edge. The edges carry the Design-Index path, so
per-file replacement (D-PHUSE-22) renews them when the file changes and drops
them when it disappears. Type resolution (REQ-RELATIONSHIPS-2) skips them.

`Store.neighbors` returns outgoing `serves` edges for a hit that uniquely
defines the decision anchor and incoming ones for a hit that uniquely defines
the requirement anchor. Query expansion resolves the other endpoint with the
same resolver in both directions and keeps the stored direction in `via`. The
GraphML export resolves both endpoints and drops the edge when either endpoint
does not resolve to an exported chunk, so `serves` never creates external
nodes.
