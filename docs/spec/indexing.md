## S-PHUSE-02: Indexing


### REQ-PHUSE-05: Incremental indexing
`phuse index` MUST index only files whose SHA-256 changed against the index.
Unchanged files MUST NOT trigger embedding recomputation.

### REQ-PHUSE-06: Full re-index
`phuse index --full` MUST rebuild the index for all files.

### REQ-PHUSE-07: Deleted files
`phuse index` MUST remove deleted source files from the index.

### REQ-PHUSE-08: File selection
Indexing MUST cover files with extensions `.cpp .cc .cxx .c .h .hh .hpp .hxx
.ipp .inl`. Indexing MUST additionally cover `.md` files whose repository path
starts with `spec/` or `docs/` (REQ-PHUSE-35). Indexing MUST exclude
`.gitignore` name entries, `build`-like directories, and `.git`, `.github`,
`node_modules`.

### REQ-PHUSE-09: Index location
The index MUST live outside the repository at
`~/.cache/phuse/indexes/<repo-hash>.db`.

### REQ-PHUSE-45: Python file selection
Indexing MUST cover files with the extension `.py`. Indexing MUST exclude
`__pycache__` directories. A `.py` file MUST be chunked by the Python chunker
(REQ-PHUSE-46 to REQ-PHUSE-50), never by the C++ chunker.
