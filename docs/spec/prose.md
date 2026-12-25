---
aspect: PROSE
---

## S-PROSE-1: Prose chunking

### REQ-PROSE-1: Markdown scope
phuse MUST index `.md` files under `spec/` and `docs/` of the repository.
`.md` files at any other repository path MUST NOT be indexed.

### REQ-PROSE-2: Prose chunking
A Markdown document MUST be chunked at `##` and `###` headings. A `#` heading
MUST start the document root chunk. Text before the first heading MUST form
its own chunk. A section shorter than 200 characters MUST be merged into its
parent chunk. A section whose heading contains an anchor (REQ-PROSE-3) MUST
NOT be merged into its parent chunk. A chunk without a parent chunk MUST NOT
be merged. Every prose chunk MUST carry the ancestor heading path as context,
with the document title as its first context entry, and the document title
MUST appear exactly once in the context.

### REQ-PROSE-3: Anchor aliases
An anchor matching `S-<NAME>-<NN>`, `REQ-<NAME>-<NN>`, or `D-<NAME>-<NN>`
occurring in a prose chunk MUST be stored as an alias of that chunk. `<NAME>`
is a run of two or more characters that starts with an uppercase letter and
continues with uppercase letters or digits. `phuse sym <anchor>` MUST find
the chunk through its aliases. The chunk symbol MUST be the heading path
joined with ` :: `. The short form `D-<NN>` without `<NAME>` MUST NOT
produce an alias.

