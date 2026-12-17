## S-PHUSE-01: Scope

### REQ-PHUSE-01: Local execution
phuse MUST run fully locally. The `phuse setup` command MUST be the only phuse
command that accesses the network.

### REQ-PHUSE-02: Self-contained artifacts
This repository MUST contain all phuse artifacts (code, tests, spec, design).
The phu-sequential repository MUST NOT contain phuse artifacts.

### REQ-PHUSE-03: Library-first layering
The library modules (`phuse.store`, `phuse.indexer`, `phuse.query`, `phuse.chunker`,
`phuse.embedder`, `phuse.prose`, `phuse.graph`) MUST provide the full functionality.
The CLI MUST be a thin layer
over the library modules.

### REQ-PHUSE-04: No network service
phuse MUST NOT require a network service (no REST endpoint, no mandatory daemon).
