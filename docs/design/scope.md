# phuse — Design: Scope

Design decisions for the S-PHUSE-01 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[README.md](README.md).

## D-PHUSE-01: Library layer without a service

`index_repo(store, embedder, repo)` and `search(store, embedder, query)` are
the two primary API entry points. The CLI consumes only this layer. A future
MCP server or hook adapter consumes the same library (REQ-PHUSE-03,
REQ-PHUSE-04). phuse runs fully locally; `phuse setup` is the only command
that touches the network (REQ-PHUSE-01).
