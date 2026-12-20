---
slug: GRAPHCLUSTERING
---

# phuse — Design: Graph Clustering

Design decisions for the S-GRAPHCLUSTERING-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-46: Cluster hierarchy via scipy

`scipy` moves from the dev extra to a base dependency in `pyproject.tom`
(`scipy>=1.11`, the line already pinned for development): the clustering
layout is a user-facing export feature, and an optional extra would force a
second install step for one `--layout` value (in contrast to `phuse[mcp]`,
which gates an entire subcommand, D-PHUSE-34). The hierarchy comes from
`scipy.cluster.hierarchy.linkage(method="average")` over the condensed
cosine distance vector computed by `scipy.spatial.distance.pdist(metric="cosine")`
on the float32 embedding rows ordered by chunk id — the rows are
L2-normalized (D-PHUSE-10), so cosine distance equals `1 - x_i . x_j`, and
`pdist` produces exactly one entry per pair `i < j` without forming the full
similarity matrix. The cut is `scipy.cluster.hierarchy.fcluster(t=6,
criterion="maxclust")`: `maxclust` yields the largest cluster count not
exceeding 6, which is the notebook behavior this aspect derives from.
`linkage` and `fcluster` are deterministic functions of the condensed
vector, so identical store content yields identical hierarchies and cluster
ids; `fcluster` ids are 1-based, matching the positive-integer rule
(REQ-GRAPHCLUSTERING-2 to REQ-GRAPHCLUSTERING-6, REQ-GRAPHCLUSTERING-12).
Evidence for the selected version: scipy 1.18.1 is installed in the
development environment and produced the reference run on the phuse store
(630 embeddings, 6 clusters).

## D-PHUSE-47: Clustering layout reuses the PCA coordinate machinery

`--layout clustering` reuses the existing PCA projection and coordinate
pipeline (`_pca_coordinates`, centroid means, and grid fallback, D-PHUSE-38)
and adds one node key: `phuse_cluster` with GraphML type `int`. Chunk nodes
carry their `fcluster` id (1 to 6, D-PHUSE-46); every node without a cluster
id — file nodes, external nodes — carries 0, the sentinel that keeps the
attribute present on every exported node for Gephi partition coloring.
Degenerate cluster input (zero or one embedding row) leaves every chunk node
at 0 and the coordinate rules of the PCA layout apply unchanged, including
the grid fallback for degenerate PCA input (referenced through
REQ-GRAPHCLUSTERING-10). The clustering layout is an export projection like
the file graph (D-PHUSE-37): no cluster id, hierarchy, or fit result enters
the store or the query path
(REQ-GRAPHCLUSTERING-1, REQ-GRAPHCLUSTERING-7 to REQ-GRAPHCLUSTERING-14).
