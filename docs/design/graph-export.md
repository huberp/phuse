---
slug: GRAPHEXPORT
---

# phuse — Design: Graph Export

Design decisions for the S-GRAPHEXPORT-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-21: GraphML export

Serves: `REQ-GRAPHEXPORT-1` to `REQ-GRAPHEXPORT-12`
Decision: The exporter builds one directed GraphML document with `xml.etree`.
Risk: Resolving endpoints against only the filtered nodes can misclassify excluded chunks as external.
Constraint: The exporter MUST resolve endpoints before applying the kind filter.
RejectedAlternatives: GEXF binds the export to Gephi; DOT targets layout rather than graph exchange.

`phuse graph` writes one directed GraphML document with stdlib `xml.etree` —
no new dependency, and GraphML is the tool-independent exchange standard that
Gephi, yEd, Cytoscape, NetworkX, and igraph all read (GEXF would be the
Gephi-private choice; DOT binds the output to a layout engine, both wrong for
a tool-agnostic export). Chunk node ids are the chunk ids, which are already
deterministic given identical index content. Ordinary endpoint symbols resolve
to the lowest-id chunk carrying that symbol. Citation targets and `serves`
endpoints use the store resolver in [relationships.md](relationships.md)
(`D-PHUSE-45`, `D-PHUSE-58`).
Unresolved type endpoints —
types the repository only consumes, such as JUCE `Component` or `String` —
are exported as external nodes (`kind` `external`) instead of being dropped:
the type docking points of the codebase stay visible in the graph. External
nodes are created only for the type-carrying relations (`inherits`, `uses`,
`has-a`) and never for `calls`: unresolved call targets are almost entirely
method names on external containers (`push_back`, `begin`), which would flood
the graph with noise, while the interesting external signal is which types
the code docks onto. Externals are created in a second pass over kept edges
only, so a `--kind spec` export naturally contains none (their code neighbors
are filtered out first) — the first implementation created them eagerly and
leaked externals into filtered exports, which the tests caught. The visual
mapping (color by kind, edge color by relation, size by in-degree)
stays a Gephi-side decision instead of being baked into the export
(REQ-GRAPHEXPORT-1 to REQ-GRAPHEXPORT-12).

## D-PHUSE-27: Graph image workflow

The manual `graph` workflow (`.github/workflows/graph.yml`, `workflow_dispatch`
only) indexes this repository, exports the full GraphML (`phuse graph --out`,
all kinds, external nodes included), renders it to PNG via
`scripts/render_graph.py`, and attaches the PNG as a workflow artifact. The
render maps color by kind, edge color by relation, and size by in-degree —
the visual mapping stays in the render script and out of the export
(D-PHUSE-21). Indexing runs without a model download: the hash embedder
fallback (D-PHUSE-8) carries the run, because graph edges are extracted at
parse time and do not depend on embeddings (D-PHUSE-13). `networkx` and
`matplotlib` are dev extras only; a runtime dependency would violate the
dependency budget of D-PHUSE-7, and the render test skips when they are
absent (REQ-GRAPHEXPORT-1).

## D-PHUSE-37: Export-only file graph

`export_graphml()` derives file nodes from the distinct paths of the chunk rows
retained by the active kind filter. The file graph is an in-memory export
projection; it never becomes store state and does not participate in symbol
resolution or querying (REQ-GRAPHEXPORT-13 to REQ-GRAPHEXPORT-16).
`chunk-of` edges are generated in the same projection and obey the relation
filter (REQ-GRAPHEXPORT-5, REQ-GRAPHEXPORT-14). Export statistics count every
emitted node and edge, including this projection. Helper structure and emission
order are implementation latitude; deterministic output and existing
chunk/external endpoint resolution remain constraints.

## D-PHUSE-38: Export-only PCA layout

The optional PCA layout is computed in `phuse.graph` from stored embeddings at
export time. NumPy SVD provides the projection; no database schema, persisted
layout, or query path changes. The export reads embeddings in chunk-id order
without changing `Store.load_vectors()`, so existing query ordering remains
untouched. Chunk coordinates are derived first, followed by file and external
centroids and the deterministic grid fallback (REQ-GRAPHEXPORT-17 to
REQ-GRAPHEXPORT-30). Private helper structure, floating-point serialization,
and XML emission order are implementation latitude; the specified ordering,
sign normalization, centroid sets, and fallback formula remain constraints.
