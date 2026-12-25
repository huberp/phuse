---
aspect: GRAPHSIMILARITY
---

## S-GRAPHSIMILARITY-1: Graph similarity edges


### REQ-GRAPHSIMILARITY-1: Similarity edge activation
`phuse graph` MUST export similarity edges only when `--similar
threshold|knn|mutual` is supplied.

### REQ-GRAPHSIMILARITY-2: Similarity input
The similarity computation MUST use the embeddings of all indexed chunks that
have an embedding, independently of `--kind` and `--rel`.

### REQ-GRAPHSIMILARITY-3: Pair similarity
The pair similarity of two distinct chunks MUST be the cosine of their
embeddings. A chunk MUST NOT form a pair with itself.

### REQ-GRAPHSIMILARITY-4: Threshold mode
With `--similar threshold`, a pair MUST become a similarity edge exactly when
its pair similarity is at least `--sim-min`.

### REQ-GRAPHSIMILARITY-5: Neighbour set
The neighbour set of a chunk MUST hold the `--sim-k` other chunks with the
highest pair similarity to that chunk. Equal pair similarities MUST rank the
lower chunk id first. When fewer than `--sim-k` other chunks exist, the
neighbour set MUST hold all other chunks.

### REQ-GRAPHSIMILARITY-6: Knn mode
With `--similar knn`, a pair MUST become a similarity edge exactly when one of
its chunks is in the neighbour set of the other chunk.

### REQ-GRAPHSIMILARITY-7: Mutual mode
With `--similar mutual`, a pair MUST become a similarity edge exactly when each
of its chunks is in the neighbour set of the other chunk and its pair
similarity is at least `--sim-min`.

### REQ-GRAPHSIMILARITY-8: Mode defaults
Without `--sim-min`, `--similar threshold` MUST use `--sim-min 0.7`. Without
`--sim-k`, `--similar knn` MUST use `--sim-k 5`. Without `--sim-k`,
`--similar mutual` MUST use `--sim-k 10`. Without `--sim-min`, `--similar
mutual` MUST use `--sim-min 0.5`.

### REQ-GRAPHSIMILARITY-9: Parameter ranges
`phuse graph` MUST exit with code 2 when `--sim-k` is below 1. `phuse graph`
MUST exit with code 2 when `--sim-min` is outside the closed interval from -1
to 1.

### REQ-GRAPHSIMILARITY-10: Unused parameters
`phuse graph` MUST exit with code 2 when `--sim-k` or `--sim-min` is supplied
without `--similar`. `phuse graph` MUST exit with code 2 when `--sim-k` is
supplied with `--similar threshold`. `phuse graph` MUST exit with code 2 when
`--sim-min` is supplied with `--similar knn`.

### REQ-GRAPHSIMILARITY-11: Hash embedder refusal
`phuse graph --similar` MUST exit with code 2 when the store records the hash
embedder (see `REQ-MODELSELECTION-5` in `model-selection.md`). In that case
`phuse graph` MUST NOT write the output file.

### REQ-GRAPHSIMILARITY-12: Similarity edge representation
Each similarity edge MUST appear once per pair, from the lower chunk id to the
higher chunk id, with `rel` set to `similar`.

### REQ-GRAPHSIMILARITY-13: Exported endpoints
A similarity edge MUST be exported only when both of its chunks are exported
chunk nodes.

### REQ-GRAPHSIMILARITY-14: Relation filter
When `--rel` is supplied without `similar`, `phuse graph` MUST NOT export
similarity edges.

### REQ-GRAPHSIMILARITY-15: Similarity weight
Each similarity edge MUST carry `weight` set to its pair similarity.

### REQ-GRAPHSIMILARITY-16: Layout independence
Similarity edges MUST NOT change the `x`, `y`, or `phuse_cluster` attribute of
any exported node.

### REQ-GRAPHSIMILARITY-17: Similarity reproducibility
Repeated exports with identical store contents and options MUST produce
identical similarity edges.

### REQ-GRAPHSIMILARITY-18: No persisted similarity
`phuse graph` MUST NOT persist similarity edges or pair similarities in the
SQLite store.

### REQ-GRAPHSIMILARITY-19: No query impact
Similarity edges MUST NOT change query behavior.
