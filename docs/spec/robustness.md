---
aspect: ROBUSTNESS
---

## S-ROBUSTNESS-1: Robustness


### REQ-ROBUSTNESS-1: Store concurrency
The SQLite database MUST run in WAL mode. Per-file replacement in the index
MUST be transactional.

### REQ-ROBUSTNESS-2: No silent corruption
A parse, embedding, or database error MUST abort the operation with exit code 2,
or MUST route the affected file through the fallback path (REQ-CHUNKING-6). An
error MUST NOT produce silently wrong results.
