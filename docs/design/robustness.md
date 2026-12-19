---
slug: ROBUSTNESS
---

# phuse — Design: Robustness

Design decisions for the S-ROBUSTNESS-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-11: WAL mode and transactional per-file replacement

Parallel readers (CLI + API) do not block each other; each file is replaced
atomically. A crash leaves the previous file state (REQ-ROBUSTNESS-1,
REQ-ROBUSTNESS-2).
