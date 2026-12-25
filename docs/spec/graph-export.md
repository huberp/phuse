---
aspect: GRAPHEXPORT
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
that symbol, except for `implements` and `tests` targets and `serves`
endpoints. `phuse graph` MUST resolve those endpoints as specified in
[relationships.md](relationships.md) (`REQ-RELATIONSHIPS-7`,
`REQ-RELATIONSHIPS-9`). `phuse graph` MUST drop an edge with such an endpoint
that does not resolve.

### REQ-GRAPHEXPORT-7: Kind-filtered edge removal
An edge MUST be dropped when an endpoint is a chunk excluded by the active
kind filter.

### REQ-GRAPHEXPORT-8: Unresolved call removal
An edge with relation `calls` MUST be dropped when an endpoint is not a chunk
symbol.

### REQ-GRAPHEXPORT-9: External nodes without kind filter
When no kind filter is active, an endpoint that is not a chunk symbol MUST be
exported as an external node with `kind` `external`, except for endpoints
excluded by `REQ-GRAPHEXPORT-6` or `REQ-GRAPHEXPORT-8`.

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

### REQ-GRAPHEXPORT-17: PCA layout activation
`phuse graph` MUST enable the PCA layout only when `--layout pca` is supplied.

### REQ-GRAPHEXPORT-18: PCA input
The PCA fit MUST use the embeddings of all indexed chunks that have an
embedding, with rows ordered by chunk id, independently of `--kind` and `--rel`.

### REQ-GRAPHEXPORT-19: PCA computation
The PCA fit MUST center each column of the embedding matrix `X` using its mean
vector `μ` and compute the singular value decomposition of the centered matrix.

### REQ-GRAPHEXPORT-20: Principal components
The first two principal components MUST be the first two right singular vectors
of the centered matrix, ordered by decreasing singular value.

### REQ-GRAPHEXPORT-21: Component signs
Each principal component MUST be sign-normalized so that its
largest-absolute-value entry is positive, with ties resolved by the lowest
column index.

### REQ-GRAPHEXPORT-22: Chunk coordinates
Each exported chunk node MUST receive `x = (X_i - μ) · v1` and
`y = (X_i - μ) · v2`, where `v1` and `v2` are the normalized components from
REQ-GRAPHEXPORT-20 and REQ-GRAPHEXPORT-21.

### REQ-GRAPHEXPORT-23: Coordinate attributes
With `--layout pca`, every exported node MUST carry numeric `x` and `y`
attributes with GraphML type `double`.

### REQ-GRAPHEXPORT-24: File node coordinates
Each file node MUST receive the arithmetic mean of the PCA coordinates of all
exported chunks with the same `path` that have PCA coordinates.

### REQ-GRAPHEXPORT-25: External node coordinates
For each external node, the arithmetic mean of the PCA coordinates of its
adjacent exported chunk nodes through kept edges MUST define `x` and `y`, using
only chunk nodes with PCA coordinates.

### REQ-GRAPHEXPORT-26: Deterministic grid fallback
Each exported node without a PCA coordinate or centroid MUST receive coordinates
from this algorithm:

1. Sort the fallback nodes lexicographically by node id.
2. Let `m` be their count. If `m = 0`, assign no positions. Otherwise let
   `c = ceil(sqrt(m))`.
3. Let `r = ceil(m/c)`.
4. Let `xmin`, `xmax`, `ymin`, and `ymax` be the minimum and maximum of all
   coordinates assigned before fallback placement. If none exist, use `0` and
   `1` for both axes.
5. Assign zero-based row-major indices `i`, with `col = i mod c` and
   `row = floor(i/c)`.
6. Use `x = xmin + col * (xmax - xmin) / max(c - 1, 1)`.
7. Use `y = ymin + row * (ymax - ymin) / max(r - 1, 1)`.
8. If `xmax = xmin`, use `x = xmin + col`. If `ymax = ymin`, use
   `y = ymin + row`.

### REQ-GRAPHEXPORT-27: Degenerate PCA input
If the PCA input has zero or one row, if its centered matrix has rank below
two, or if the first two singular values are equal, the PCA layout MUST assign
the deterministic grid fallback to every exported node.

### REQ-GRAPHEXPORT-28: Reproducibility
Repeated exports with identical store contents and options MUST produce
identical node coordinates.

### REQ-GRAPHEXPORT-29: No persisted layout
The PCA layout MUST NOT persist coordinates or fitted components in SQLite.

### REQ-GRAPHEXPORT-30: No query impact
The PCA layout MUST NOT change query behavior.

### REQ-GRAPHEXPORT-31: Edge weight attribute
Every exported edge MUST carry the attribute `weight`. The document MUST
declare `weight` with GraphML type `double`.

### REQ-GRAPHEXPORT-32: Unit edge weight
Each exported edge with a relation other than `similar` MUST carry `weight`
set to 1.
