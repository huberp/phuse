## S-PHUSE-07: Robustness


### REQ-PHUSE-28: Store concurrency
The SQLite database MUST run in WAL mode. Per-file replacement in the index
MUST be transactional.

### REQ-PHUSE-29: No silent corruption
A parse, embedding, or database error MUST abort the operation with exit code 2,
or MUST route the affected file through the fallback path (REQ-PHUSE-15). An
error MUST NOT produce silently wrong results.
