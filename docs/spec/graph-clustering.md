---
aspect: GRAPHCLUSTERING
---

## S-GRAPHCLUSTERING-1: Graph clustering layout


### REQ-GRAPHCLUSTERING-1: Clustering layout activation
`phuse graph` MUST enable the clustering layout only when `--layout
clustering` is supplied.

### REQ-GRAPHCLUSTERING-2: Cluster fit input
The cluster fit MUST use the embeddings of all indexed chunks that have an
embedding, with rows ordered by chunk id, independently of `--kind` and
`--rel`.

### REQ-GRAPHCLUSTERING-3: Pair distances
The cluster fit MUST use exactly one cosine distance per pair `i < j` of the
cluster fit matrix, without the diagonal and without symmetric duplicates.

### REQ-GRAPHCLUSTERING-4: Average linkage
The cluster fit MUST apply average linkage to the pair distances.

### REQ-GRAPHCLUSTERING-5: Cluster cut
The hierarchy MUST be cut into at most 6 clusters.

### REQ-GRAPHCLUSTERING-6: Cluster ids
A cluster id MUST be a positive integer.

### REQ-GRAPHCLUSTERING-7: Chunk cluster attribute
With `--layout clustering`, each exported chunk node MUST carry the attribute
`phuse_cluster` set to the cluster id of its chunk.

### REQ-GRAPHCLUSTERING-8: Unclustered node attribute
Each exported node without a cluster id MUST carry `phuse_cluster` set to 0.
This is given that the clustering algorithm sets cluster ids greater or equal to 1.

### REQ-GRAPHCLUSTERING-9: Cluster attribute type
With `--layout clustering`, the document MUST declare `phuse_cluster` with
GraphML type `int`.

### REQ-GRAPHCLUSTERING-10: Clustering layout coordinates
With `--layout clustering`, every exported node MUST carry numeric `x` and
`y` attributes as defined for `--layout pca` (see `REQ-GRAPHEXPORT-19` to
`REQ-GRAPHEXPORT-27` in `graph-export.md`).

### REQ-GRAPHCLUSTERING-11: Degenerate cluster input
If the cluster fit input has zero or one row, each exported chunk node MUST
receive `phuse_cluster` set to 0.

### REQ-GRAPHCLUSTERING-12: Cluster reproducibility
Repeated exports with identical store contents and options MUST produce
identical `phuse_cluster` values.

### REQ-GRAPHCLUSTERING-13: No persisted clusters
The clustering layout MUST NOT persist cluster ids or the hierarchy in the
SQLite store.

### REQ-GRAPHCLUSTERING-14: No query impact
The clustering layout MUST NOT change query behavior.
