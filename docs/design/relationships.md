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
otherwise raw text). At query time: one hop in both directions, neighbors with
score × 0.5, marked via `via` — the user sees why a hit is listed.
Relationships are deliberately not indexed as their own embedding chunks:
they bloat the index and displace real code hits; the precise relationship
semantics come from the graph (REQ-RELATIONSHIPS-1 to REQ-RELATIONSHIPS-4).

## D-PHUSE-20: Heading hierarchy as `contains` edges

Every emitted prose section gets a `contains` edge from its nearest emitted
ancestor section, stored in the existing `edges` table. Graph expansion
treats `contains` like `inherits` or `calls`: a hit on a section pulls its
subsections in at score × 0.5 with `via` provenance. The code↔spec cross-link
(code comments citing spec anchors → `specified-by` edges) is deliberately deferred to
its own step; this decision only covers structure internal to the documents
(REQ-RELATIONSHIPS-5).

## D-PHUSE-22: Edges carry their source file

The `edges` table stores the file each edge was extracted from, and
`replace_file` deletes that file's old edges before inserting the new ones.
Without this, renamed or refactored symbols left stale edges behind: symbols
that no chunk carried anymore, which surfaced as external-external node pairs
in the GraphML export and as dead expansion targets in queries — silently
wrong data, found by the `--kind spec` export containing external nodes that
must not exist (REQ-RELATIONSHIPS-6). Legacy databases without the `path` column are
migrated by dropping the `edges` table; one `phuse index --full` run rebuilds
it.
