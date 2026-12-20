---
slug: RELATIONSHIPS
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
edge (REQ-RELATIONSHIPS-7).

### REQ-RELATIONSHIPS-7: Code-to-spec edges
For each `implements:` comment (REQ-SCOPE-2 and D-PHUSE-44) and `tests:` comment
(D-PHUSE-43) above a definition, `phuse index` MUST store an `implements` or
`tests` edge from the symbol of that definition's chunk to each cited anchor.
The edge target MUST be the anchor itself. Graph expansion MUST resolve the
anchor to the spec chunk carrying it as an alias, in both directions, with
`via` provenance. A citation comment MUST NOT change the `embed_text` or the
full-text content of any chunk.
