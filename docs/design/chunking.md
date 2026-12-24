---
slug: CHUNKING
---

# phuse — Design: Chunking

Design decisions for the S-CHUNKING-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-2: Symbol-boundary chunking

`function_definition`, `class_specifier`, `struct_specifier`,
`enum_specifier`, and macros define chunk boundaries. Classes are indexed as a
shell chunk (header + fields) plus one chunk per method. Methods are the
semantic search unit; the class shell carries fields and inheritance.
Namespaces become part of symbol and embedding text
(`phu::SemanticIndex::insert`), so embeddings can distinguish class paths.
Template headers are prepended to the signature (REQ-CHUNKING-1).

## D-PHUSE-3: Embedding text order

The embedding text reads: doc comment → namespace context → symbol → signature
→ body. Embedding models weight early tokens stronger; the comment and the
symbol path anchor the chunk semantically, while the body alone often does not
(REQ-CHUNKING-3).

## D-PHUSE-4: Doc comments attach to the following chunk

Comments are collected as preceding sibling nodes and attached to the next
chunk. Doxygen text often carries the semantics that the body does not express
(REQ-CHUNKING-2).

## D-PHUSE-5: Split large functions, merge small declarations

Large functions are split at `compound_statement` child boundaries (~1200
characters per part); a cut never lands inside an expression. Small
declarations (macros, one-liners) go into the per-file preamble chunk, so
mini-chunks do not clog the index (REQ-CHUNKING-4, REQ-CHUNKING-5).

## D-PHUSE-6: Line-window fallback on parser errors

`tree.root_node.has_error` adds line-window chunks (80 lines). Macro-heavy or
intentionally non-compiling files stay searchable; the symbol chunks from the
parsed parts are preserved. The file is never dropped (REQ-CHUNKING-6).

## D-PHUSE-15: Accepted gap — `#ifdef` branches indexed twice

Preprocessor branches produce chunks for both branches; deduplication only
applies to identical edges, not chunks. Accepted for the prototype; the
production path resolves this via `cond` metadata (REQ-CHUNKING-1).

## D-PHUSE-23: Symbols from the full declarator path

`_func_name` (chunker.py:64) walks the declarator breadth-first and returns
the first identifier-like node, so the out-of-line definition
`LaneCommand::LaneCommand(...)` in a namespace yields the class's symbol and
collides with it (REQ-CHUNKING-7). The tree-sitter-cpp AST puts the full
qualifier chain inside the `function_declarator`'s declarator field as a
`qualified_identifier` whose name children, in source order, are
`namespace_identifier` segments (the class qualifiers) followed by the member
name — an `identifier`, `destructor_name` (keeping the `~`), `operator_name`
(keeping e.g. `operator==`), or `template_function`. A return-type qualifier
such as `LaneCommand::UPtr` sits outside the `function_declarator` and is
never part of that chain, so it cannot leak into the symbol.

The design replaces the single-name result with a name path: a new helper
follows the declarator field through pointer and reference wrappers until it
reaches a `qualified_identifier` and returns all of its name parts;
`_handle_function` joins this path after the namespace context that `_walk`
accumulates, so
`ns::Class::Ctor`, `ns::Class::~Ctor`, `ns::Class::method` and
`ns::Class::operator==` become the symbols, and nested qualifiers
(`Outer::Inner::method`) are kept segment by segment. When the chain contains
no `qualified_identifier` — free functions and in-class definitions — the
helper falls back to today's innermost-name behavior, which is what keeps
REQ-CHUNKING-7's in-class symbol form unchanged. Kind assignment stays
untouched: out-of-line members keep `kind=function` because the class
qualifier lives in the declarator, not in the context list.

Consequences stay inside the chunker: function-part symbols inherit the
qualified base (`ns::Class::Ctor#i/n`, REQ-CHUNKING-4) while the parked
edge-vs-part mismatch (FOR_LATER) is unchanged; the embedding text picks the
qualified symbol up via REQ-CHUNKING-3; the vocabulary gains the qualifier
parts through the existing camelCase splitting. No store schema change, so
no table migration — but existing symbols shift, hence one
`phuse index --full` rebuild (REQ-INDEXING-1), after which the 54 previously
edgeless class chunks carry their `inherits`/`has-a` edges again. Mirrored
by tests on an out-of-line fixture: constructor, destructor, operator, and
plain method symbols, the collision prohibition of REQ-CHUNKING-7, and the
unchanged in-class form; the FOR_LATER entry "out-of-line constructor
symbol collides with class symbol" leaves the list through this step.

## D-PHUSE-25: Per-language chunkers behind one dispatch seam

`chunk_source` dispatches by file extension to one chunker module per
language (`chunker_cpp`, `chunker_python`). The shared `Chunk` and
`FileResult` model, the line-window fallback (D-PHUSE-6), and the
preamble merge (D-PHUSE-5) stay language-independent. `tree-sitter-python`
ships as a core dependency next to `tree-sitter-cpp`: a language option or an
optional extra would add an end-user decision that file detection already
answers. A plugin registry would be machinery for two languages and is
deliberately not built (REQ-INDEXING-6, REQ-CHUNKING-8).

## D-PHUSE-26: Python constructs mapped onto the existing chunk model

The Python walker maps its constructs onto the existing chunk machinery
instead of inventing new chunk kinds: docstrings become `doc_comment`
(REQ-CHUNKING-9), the module docstring and imports form the `preamble` chunk
(REQ-CHUNKING-10), decorators become part of the signature (REQ-CHUNKING-11).
The preamble also absorbs other module-level statements such as constant
assignments, so a module loses no top-level content to indexing. Class
chunks carry the header line and the docstring only — the same shell form
as C++ — while every method stays its own chunk; the class body is not
duplicated across chunks.
Symbols join the file path, enclosing classes, and the definition name with
`::`, the separator the store and query layers already resolve
(REQ-CHUNKING-8). Edge extraction covers `inherits`, `calls`, and `uses`
(REQ-CHUNKING-12); `has-a` is not extracted because Python attribute types are
usually absent from the syntax — an accepted gap in the spirit of D-PHUSE-15.
`uses` is heuristic: the grammar has no type-reference node, so the walker
emits a `uses` edge for every bare `identifier` matching the class-name
convention (`^[A-Z][A-Za-z0-9_]*$`, constants `True`, `False`, `None`
excluded) inside a function body. The heuristic over-approximates: a call
target or a capitalized local also emits `uses`. Edge resolution
(REQ-RELATIONSHIPS-2) filters unknown names, so over-approximation costs precision
in the graph, not correctness.

## D-PHUSE-54: chunk_source contract

Serves: REQ-CHUNKING-1, REQ-CHUNKING-6, REQ-CHUNKING-8
Decision: `chunk_source` is the single entry point for chunking one file and dispatches by file extension.
Risk: callers that pick a language chunker themselves diverge from the dispatch rule (D-PHUSE-25), and a parse failure that raises aborts a whole index run.
Constraint: callers MUST NOT call a language chunker directly.
Contract: pre: `path` is the repository-relative path and `source` is the file content as bytes; post: the result carries the same `path`, the chunks of the file, and its edges, a `.py` path goes to the Python chunker and every other path to the C++ chunker; inv: malformed source returns a result with chunks (D-PHUSE-6) and does not raise.
RejectedAlternatives: a registry of chunkers keyed by extension (rejected: two languages do not justify it, see D-PHUSE-25).
