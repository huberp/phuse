---
aspect: CHUNKING
---

## S-CHUNKING-1: Chunking


### REQ-CHUNKING-1: Symbol boundaries
Chunks MUST follow symbol boundaries (functions, methods, class and struct
shells, enums, macros). Chunks MUST NOT follow fixed token windows.

### REQ-CHUNKING-2: Doc comments
A comment directly preceding a definition MUST be attached to the definition's
chunk.

### REQ-CHUNKING-3: Embedding text
The chunk text used for embeddings MUST contain, in this order: doc comment,
namespace context, symbol, signature, body.

### REQ-CHUNKING-4: Large functions
A function above the size limit (2000 characters) MUST be split at statement
boundaries into numbered part chunks (`symbol#i/n`).

### REQ-CHUNKING-5: Small declarations
Small declarations (macros, one-line declarations, small enums) MUST be merged
into one preamble chunk per file.

### REQ-CHUNKING-6: Parse-error fallback
On parser errors, the file MUST additionally be indexed as line-window chunks.
The file MUST NOT be dropped.


### REQ-CHUNKING-7: Qualified symbols for out-of-line member definitions
The chunker MUST derive the symbol of a function or method definition from
its fully qualified declarator: the enclosing namespace context followed by
every qualifier of the declarator name. An out-of-line member definition —
constructor, destructor, operator, or method written as `Class::name` — MUST
carry the class qualifier in its symbol (`ns::Class::name`). A definition
inside its class body MUST keep the symbol form it already has. A chunk of
kind `class`, `struct`, or `enum` MUST NOT share its symbol with a chunk of
kind `function`, `method`, or `function-part`. The symbol derivation MUST NOT
change edge extraction, kind assignment, or the lowest-id resolution of
REQ-GRAPHEXPORT-6: the collision MUST be removed at the symbol, not at the
resolution. Because symbols change, an existing index MUST be rebuilt with
`phuse index --full` (REQ-INDEXING-1).

### REQ-CHUNKING-8: Python symbol boundaries
The Python chunker MUST emit chunks at symbol boundaries: top-level functions,
classes, methods, and nested classes. A Python symbol MUST start with the file
path relative to the repository root without extension, with `/` replaced by
`::`, followed by the enclosing class and the definition name, joined with
`::` (`src::phuse::store::Store`). The `::` form MUST match the C++ symbol
form (REQ-CHUNKING-7), so symbol lookup, aliases, and edge resolution stay
language-independent (REQ-RELATIONSHIPS-2, REQ-QUERY-3).

### REQ-CHUNKING-9: Python docstrings
The docstring of a module, class, or function MUST be attached to that
definition's chunk as its doc comment.

### REQ-CHUNKING-10: Python preamble
The module docstring and import statements MUST be merged into one preamble
chunk per file (REQ-CHUNKING-5).

### REQ-CHUNKING-11: Python decorators
A decorator line MUST be part of the decorated definition's signature. A
decorator MUST NOT change the definition's symbol.

### REQ-CHUNKING-12: Python edges
The Python chunker MUST extract the edge relations of REQ-RELATIONSHIPS-1 that the
syntax carries: `inherits` (base classes), `calls` (callee names), `uses`
(referenced names in function bodies).

### REQ-CHUNKING-13: C++ citation comments
The C++ chunker MUST omit comment lines that carry an `implements:` or `tests:`
marker from a chunk's doc comment. Other lines of the same comment block MUST
stay attached (REQ-CHUNKING-2).

### REQ-CHUNKING-14: Chunking time budget
The chunker MUST chunk a C++ file or a Python file of at most 1 MB (1,048,576
bytes) in at most 1 s. The time is the median wall-clock duration of 3 calls
on the CI runner.
