---
aspect: GRAPHSIMILARITY
---

# phuse — Design: Graph Similarity

## D-PHUSE-61: Blockwise NumPy pair similarity with id-ordered neighbour selection

Serves: REQ-GRAPHSIMILARITY-2, REQ-GRAPHSIMILARITY-3, REQ-GRAPHSIMILARITY-4, REQ-GRAPHSIMILARITY-5, REQ-GRAPHSIMILARITY-6, REQ-GRAPHSIMILARITY-7, REQ-GRAPHSIMILARITY-17
Decision: `src/phuse/graph.py` reads all embedding rows ordered by chunk id (the cluster fit query, D-PHUSE-46), L2-normalizes them in float64, and computes pair similarities in row blocks of 512 rows against the full matrix with the diagonal set to minus infinity. Threshold mode keeps pairs `i < j` at or above `--sim-min`; the neighbour set of a row takes the `--sim-k` largest values from an `argpartition` candidate set sorted by descending similarity, then ascending row index. Row index order equals chunk id order, so the row tie-break is the lower-chunk-id rule. Knn mode takes the union of the neighbour relations, mutual mode their intersection filtered by `--sim-min`.
Risk: A full n-by-n similarity matrix needs 8 bytes per pair and exceeds memory for stores with tens of thousands of chunks; float32 dot products on unnormalized rows drift from the cosine.
Constraint: The computation MUST NOT depend on `--kind`, `--rel`, or `--layout`; filtering happens after pair selection.
RejectedAlternatives: `scipy.spatial.distance.pdist` (rejected: the condensed vector still needs n·(n-1)/2 entries and gives no per-row neighbour order); an approximate neighbour index (rejected: adds a dependency and breaks exact reproducibility); sorting each full row (rejected: `argpartition` with a sorted candidate set yields the same order at lower cost).

## D-PHUSE-62: `--similar` option with mode-scoped parameters

Serves: REQ-GRAPHSIMILARITY-1, REQ-GRAPHSIMILARITY-8, REQ-GRAPHSIMILARITY-9, REQ-GRAPHSIMILARITY-10
Decision: `phuse graph` gains `--similar threshold|knn|mutual`, `--sim-k` (integer), and `--sim-min` (float), all defaulting to absent; `export_graphml` receives the three values, fills the per-mode defaults (threshold 0.7; knn 5; mutual 10 and 0.5), and raises `ValueError` for an out-of-range value or a parameter the mode does not use. The CLI error path of `main` turns the `ValueError` into exit code 2 with an `error:` line on stderr (D-PHUSE-14). A separate option keeps `--rel` a pure filter over relation names.
Risk: Modes as `--rel` values would mix edge generation with edge filtering and give one relation name three meanings; a silently ignored `--sim-k` hides a mistyped mode.
Constraint: Validation MUST run before the output file is opened.
RejectedAlternatives: `--rel similar-knn` and sibling values (rejected by the user: generation is not a filter); silently ignoring unused parameters (rejected: hides user errors); one combined `--sim` string such as `knn:5` (rejected: needs a custom parser).

## D-PHUSE-63: Similarity export refuses a hash-embedder store

Serves: REQ-GRAPHSIMILARITY-11
Decision: `export_graphml` reads the store marker `meta.embedder` (D-PHUSE-30) and raises `ValueError` before writing when similarity edges are requested and the marker is `hash`; a missing marker on a non-empty store reads as MiniLM (D-PHUSE-31) and passes.
Risk: Hash-embedder vectors encode token collisions, not meaning; similarity edges over them would look plausible in Gephi and mislead the reader.
Constraint: The check MUST use the store marker, not the currently selected model, because the vectors in the store are what the edges measure.
RejectedAlternatives: export with a stderr warning (rejected by the user); check the active embedder (rejected: graph export loads no embedder).

## D-PHUSE-64: Every edge carries a double `weight`

Serves: REQ-GRAPHEXPORT-31, REQ-GRAPHEXPORT-32, REQ-GRAPHSIMILARITY-12, REQ-GRAPHSIMILARITY-15
Decision: `EDGE_KEYS` gains `e_weight` (`weight`, GraphML `double`); stored edges and `chunk-of` edges carry `1.0`, similarity edges carry their pair similarity as a Python `float` string, with source the lower chunk id and `rel` `similar`. The key and value appear in every export, including exports without `--similar`.
Risk: Gephi treats a missing `weight` as 1 but ForceAtlas2 and modularity read the column only when it is declared; an edge weight present only in similarity exports would change the column set between exports.
Constraint: A stored relation MUST NOT be named `similar`; no extractor produces that name.
RejectedAlternatives: `weight` only on similarity edges (rejected by the user); a separate `similarity` attribute (rejected: Gephi layouts read `weight` only).

## D-PHUSE-65: Similarity edges are an export-only projection

Serves: REQ-GRAPHSIMILARITY-13, REQ-GRAPHSIMILARITY-14, REQ-GRAPHSIMILARITY-16, REQ-GRAPHSIMILARITY-18, REQ-GRAPHSIMILARITY-19
Decision: Similarity edges are appended after stored edges and `chunk-of` edges, only between exported chunk ids, and only when `--rel` is absent or lists `similar`. They never enter the edge rows that feed external-node centroids (REQ-GRAPHEXPORT-25), the PCA fit, or the cluster fit, so `--similar` combines with `--layout pca|clustering` without changing coordinates or cluster ids. Like the file graph (D-PHUSE-37), no similarity edge or value enters the store or the query path.
Risk: Feeding similarity edges into the layout would make coordinates depend on the chosen mode and parameters.
Constraint: Similarity edges MUST connect chunk nodes only.
RejectedAlternatives: store similarity edges in the `edges` table (rejected: query expansion would follow them and the store would depend on export parameters); a separate GraphML file (rejected: Gephi shows one graph per file).
