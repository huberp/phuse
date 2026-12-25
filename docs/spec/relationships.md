---
aspect: RELATIONSHIPS
---

## S-RELATIONSHIPS-1: Relationships


### REQ-RELATIONSHIPS-1: Edge extraction
phuse MUST extract relationship edges from the AST: `inherits` (base classes),
`has-a` (field types), `uses` (type occurrences in function bodies), `calls`
(callee identifiers).

### REQ-RELATIONSHIPS-2: Edge resolution
An edge target MUST be resolved to a known class name when the resolution is
unambiguous. Otherwise the raw source text MUST be kept.

### REQ-RELATIONSHIPS-3: Graph expansion
`phuse q` MUST expand the top hits by one hop over the edges in both
directions. Expansion hits MUST carry a `via` field and MUST scale their score
by the factor 0.5.

### REQ-RELATIONSHIPS-4: Expansion opt-out
`--no-expand` MUST disable the graph expansion.

### REQ-RELATIONSHIPS-5: Heading hierarchy edges
A prose section chunk MUST have a `contains` edge from its nearest emitted
ancestor section chunk. Graph expansion MUST treat `contains` like any other
relation.

### REQ-RELATIONSHIPS-6: Edge lifecycle
`phuse index` MUST replace the edges of a re-indexed file with the edges of
its new version. Edges of files that are no longer present MUST be removed.
An edge MUST NOT reference a symbol that no chunk in the index carries as its
own symbol after the index run, except the target of an `implements` or `tests`
edge (REQ-RELATIONSHIPS-7) and an endpoint of a `serves` edge
(REQ-RELATIONSHIPS-9).

### REQ-RELATIONSHIPS-7: Code-to-spec edges
For each `implements:` or `tests:` comment above a definition outside a fixture
block (REQ-RELATIONSHIPS-8), `phuse index` MUST store an `implements` or
`tests` edge from the symbol of that definition's chunk to each cited anchor.
The edge target MUST be the anchor itself.

An anchor definition is a chunk's own heading starting with the anchor
followed by a colon and a title. Section and requirement definitions belong
under `docs/spec/`. Decision definitions belong under `docs/design/`.
A citation target MUST resolve to its defining chunk only when exactly one
indexed chunk defines it.
Graph expansion MUST traverse resolved citation edges in both directions with
`via` provenance. Symbol search MUST retain anchor aliases for prose mentions
as specified in [prose.md](prose.md) (`REQ-PROSE-3`).

A citation comment MUST NOT change the `embed_text` or the full-text content of
any chunk.

### REQ-RELATIONSHIPS-8: Fixture blocks
A fixture block is the run of lines from a comment line carrying
`phuse-fixture: begin` to the next comment line carrying `phuse-fixture: end`.
Marker text outside a comment line does not start or end a fixture block.
`phuse index` MUST NOT store an edge for a citation comment inside a fixture
block. `phuse index` MUST NOT store an edge for a citation comment that carries
`phuse-fixture`.

### REQ-RELATIONSHIPS-9: Decision-to-requirement edges
A decision row is a table row of `docs/design/Design-Index.md` whose first cell
is exactly one decision anchor. For each requirement anchor in the last cell of
a decision row, `phuse index` MUST store a `serves` edge from the decision
anchor to the requirement anchor. A requirement range
`REQ-<ASPECT>-<a> to REQ-<ASPECT>-<b>` in that cell MUST produce one edge for each
requirement from `a` to `b`. The `serves` edges of a decision row belong to
`docs/design/Design-Index.md` (REQ-RELATIONSHIPS-6).
Both endpoints of a `serves` edge MUST resolve like a citation target
(REQ-RELATIONSHIPS-7). Graph expansion MUST traverse resolved `serves` edges in
both directions with `via` provenance.
