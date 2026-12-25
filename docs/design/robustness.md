---
aspect: ROBUSTNESS
---

# phuse — Design: Robustness

## D-PHUSE-11: WAL mode and transactional per-file replacement

Parallel readers (CLI + API) do not block each other; each file is replaced
atomically. A crash leaves the previous file state (REQ-ROBUSTNESS-1,
REQ-ROBUSTNESS-2).
