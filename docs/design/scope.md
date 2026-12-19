---
slug: SCOPE
---

# phuse — Design: Scope

Design decisions for the S-SCOPE-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-1: Library layer without a service

`index_repo(store, embedder, repo)` and `search(store, embedder, query)` are
the two primary API entry points. The CLI consumes only this layer. A future
MCP server or hook adapter consumes the same library (REQ-SCOPE-3,
REQ-SCOPE-4). phuse runs fully locally; `phuse setup` is the only command
that touches the network (REQ-SCOPE-1).
