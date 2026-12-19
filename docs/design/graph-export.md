---
slug: GRAPHEXPORT
---

# phuse — Design: Graph Export

Design decisions for the S-GRAPHEXPORT-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-21: GraphML export

`phuse graph` writes one directed GraphML document with stdlib `xml.etree` —
no new dependency, and GraphML is the tool-independent exchange standard that
Gephi, yEd, Cytoscape, NetworkX, and igraph all read (GEXF would be the
Gephi-private choice; DOT binds the output to a layout engine, both wrong for
a tool-agnostic export). Node ids are the chunk ids, which are already
deterministic given identical index content; each edge endpoint symbol
resolves to the lowest-id chunk carrying that symbol. Unresolved endpoints —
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
(REQ-GRAPHEXPORT-1 to REQ-GRAPHEXPORT-3).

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
