---
aspect: INDEXING
---

## S-INDEXING-1: Indexing


### REQ-INDEXING-1: Incremental indexing
`phuse index` MUST index only files whose SHA-256 changed against the index.
Unchanged files MUST NOT trigger embedding recomputation.

### REQ-INDEXING-2: Full re-index
`phuse index --full` MUST rebuild the index for all files.

### REQ-INDEXING-3: Deleted files
`phuse index` MUST remove deleted source files from the index.

### REQ-INDEXING-4: File selection
Indexing MUST cover files with extensions `.cpp .cc .cxx .c .h .hh .hpp .hxx
.ipp .inl`. Indexing MUST additionally cover `.md` files whose repository path
starts with `spec/` or `docs/` (REQ-PROSE-1). Indexing MUST exclude
`.gitignore` name entries, `build`-like directories, and `.git`, `.github`,
`node_modules`.

### REQ-INDEXING-5: Index location
The index MUST live outside the repository at
`~/.cache/phuse/indexes/<repo-hash>.db`.

### REQ-INDEXING-6: Python file selection
Indexing MUST cover files with the extension `.py`. Indexing MUST exclude
`__pycache__` directories. A `.py` file MUST be chunked by the Python chunker
(REQ-CHUNKING-8 to REQ-CHUNKING-12), never by the C++ chunker.

### REQ-INDEXING-7: Indexed file paths
The index MUST identify files by repository-relative paths with `/` separators
on every platform.
