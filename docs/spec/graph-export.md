---
slug: GRAPHEXPORT
---

## S-GRAPHEXPORT-1: Graph export


### REQ-GRAPHEXPORT-1: GraphML export
`phuse graph` MUST export chunks as nodes and the stored edges as edges of one
directed GraphML document. `--out` MUST set the output path; the default MUST
be `phuse.graphml` in the current working directory. Chunk node identifiers
MUST be the chunk ids.

### REQ-GRAPHEXPORT-2: Graph attributes
Every exported node MUST carry the attributes `label`, `kind`, `path`, and
`line_start`; chunk nodes use the chunk symbol as `label`. Every exported edge
MUST carry the attribute `rel`. The document MUST declare each attribute with a
GraphML `key`.

### REQ-GRAPHEXPORT-3: Export filters and endpoint resolution (group)
`phuse graph` MUST apply the requirements REQ-GRAPHEXPORT-4 to REQ-GRAPHEXPORT-12.

### REQ-GRAPHEXPORT-4: Kind filter
`--kind code|spec|all` with default `all` MUST restrict the chunk nodes
with the semantics of REQ-QUERY-6.

### REQ-GRAPHEXPORT-5: Relation filter
`--rel` MUST restrict the exported edges to a comma-separated list of
relation names.

### REQ-GRAPHEXPORT-6: Endpoint resolution
An edge endpoint symbol MUST resolve to the chunk with the lowest id carrying
that symbol.

### REQ-GRAPHEXPORT-7: Kind-filtered edge removal
An edge MUST be dropped when an endpoint is a chunk excluded by the active
kind filter.

### REQ-GRAPHEXPORT-8: Unresolved call removal
An edge with relation `calls` MUST be dropped when an endpoint is not a chunk
symbol.

### REQ-GRAPHEXPORT-9: External nodes without kind filter
When no kind filter is active, an endpoint that is not a chunk symbol and has
a relation other than `calls` MUST be exported as an external node with `kind`
`external`.

### REQ-GRAPHEXPORT-10: External nodes with kind filter
When a kind filter is active, an edge with a relation other than `calls` and an
endpoint that is not a chunk symbol MUST be dropped instead of creating an
external node.

### REQ-GRAPHEXPORT-11: External node attributes
External nodes MUST carry `label` set to the endpoint symbol, `path` empty,
and `line_start` 0.

### REQ-GRAPHEXPORT-12: External node references
An external node MUST be exported only when a kept edge references it.

### REQ-GRAPHEXPORT-13: File nodes
`phuse graph` MUST export one file node for each distinct file path of the
exported chunks, with node id `file::<path>`, `label` and `path` set to that
path, `kind` `file`, and `line_start` 0.

### REQ-GRAPHEXPORT-14: Chunk-of edges
Each exported chunk node MUST have a `chunk-of` edge to its file node unless
`--rel` excludes `chunk-of` (REQ-GRAPHEXPORT-5).

### REQ-GRAPHEXPORT-15: No persisted file graph
`phuse graph` MUST NOT persist file nodes or `chunk-of` edges in the SQLite
store.

### REQ-GRAPHEXPORT-16: No query impact
`phuse graph` MUST NOT change query behavior through file nodes or
`chunk-of` edges.
