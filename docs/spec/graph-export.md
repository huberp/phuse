---
slug: GRAPHEXPORT
---

## S-GRAPHEXPORT-1: Graph export


### REQ-GRAPHEXPORT-1: GraphML export
`phuse graph` MUST export chunks as nodes and the stored edges as edges of one
directed GraphML document. `--out` MUST set the output path; the default MUST
be `phuse.graphml` in the current working directory. Node identifiers MUST be
the chunk ids.

### REQ-GRAPHEXPORT-2: Graph attributes
Every exported node MUST carry the attributes `label` (the chunk symbol),
`kind`, `path`, and `line_start`. Every exported edge MUST carry the attribute
`rel`. The document MUST declare each attribute with a GraphML `key`.

### REQ-GRAPHEXPORT-3: Export filters and endpoint resolution
`--kind code|spec|all` with default `all` MUST restrict the exported nodes
with the semantics of REQ-QUERY-6. `--rel` MUST accept a comma-separated
list of relation names and MUST restrict the exported edges to them. An edge
endpoint symbol MUST resolve to the chunk with the lowest id carrying that
symbol. An edge MUST be dropped when an endpoint is a chunk that the kind
filter excludes. An edge with relation `calls` whose endpoint is not a chunk
symbol MUST be dropped. An edge endpoint that is not a chunk symbol and has a
relation other than `calls` MUST be exported as an external node with `kind`
`external` when no kind filter is set. When a kind filter is active, such an
edge MUST be dropped instead: external nodes exist only in unfiltered exports.
External nodes carry `label` set to the endpoint symbol; for external nodes,
`path` MUST be empty and `line_start` MUST be 0. An external node MUST be
exported only when a kept edge references it.
