# Test matrix (phuse)

Spec: `docs/SPEC.md` (wins on conflict). Design decisions: `docs/DESIGN.md` (`D-PHUSE-NN`).

## Conventions

- Sections are `## §<n> ...` (match spec §). `grep -n '^## §5' docs/test-matrix.md` finds a block, `grep -n 'REQ-PHUSE-30' docs/test-matrix.md` finds an ID. Do not read this file whole.
- ID format `REQ-PHUSE-NN`. Tests are functions in `tests/test_phuse.py`; run one with `pytest -q -k <name>`. One test may cover several IDs.
- Status: `todo` = test not yet written; `n/t` = not testable (reason). A PR that adds the test sets `todo` → `done`.

## §1 Scope

| ID | § | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-01 | 1 | `phuse setup` is the only command that accesses the network | — | run every other command with network access blocked | todo |
| REQ-PHUSE-02 | 1 | all artifacts self-contained | — | — | n/t: spec text predates the standalone extraction; artifacts live at the repository top level now |
| REQ-PHUSE-03 | 1 | library modules provide the full functionality; CLI is a thin layer | — | import `phuse.store`, `phuse.indexer`, `phuse.query`, `phuse.chunker`, `phuse.embedder` without the CLI | todo |
| REQ-PHUSE-04 | 1 | no network service | — | — | n/t: no service exists by design (D-PHUSE-01) |

## §2 Indexing

| ID | § | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-05 | 2 | incremental indexing: only changed files, no re-embedding of unchanged files | test_incremental_index_only_changes_changed_files | unchanged repo → `changed=0`, counts equal; one appended file → `changed=1` | done |
| REQ-PHUSE-06 | 2 | `--full` rebuilds the index for all files | — | index, then `--full` → every file re-indexed | todo |
| REQ-PHUSE-07 | 2 | deleted files removed from the index | — | delete a source file, re-index → its file row and chunks are gone | todo |
| REQ-PHUSE-43 | 2 | edge lifecycle: edges replaced per file, stale edges removed | test_edges_follow_file_changes | drop the `inherits` base, re-index → old edge gone, `has-a` edge kept | done |
| REQ-PHUSE-08 | 2 | file selection: C/C++ extensions, `.md` under `spec/`/`docs/`, exclusions | test_index_skips_gitignore_and_build | `src/index.cpp` indexed; `build/` excluded via `.gitignore` | done |
| REQ-PHUSE-09 | 2 | index at `~/.cache/phuse/indexes/<repo-hash>.db` | — | index a repo, db file exists outside the repo at the hashed path | todo |

## §3 Chunking

| ID | § | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-10 | 3 | chunks follow symbol boundaries | test_chunker_extracts_symbols | `phu::ChunkStore` as `class`, `phu::SemanticIndex::insert` as `method` | done |
| REQ-PHUSE-11 | 3 | doc comment attaches to the following definition | test_chunker_attaches_doc_comments | doc comments present on both class chunks | done |
| REQ-PHUSE-12 | 3 | embedding text order: doc comment, context, symbol, signature, body | — | chunk text starts with the doc comment, then context, symbol, signature, body | todo |
| REQ-PHUSE-13 | 3 | functions above 2000 characters split into `symbol#i/n` part chunks | — | function over the size limit → numbered part chunks | todo |
| REQ-PHUSE-14 | 3 | small declarations merged into one preamble chunk | — | macros and one-line declarations form one preamble chunk | todo |
| REQ-PHUSE-15 | 3 | parse-error fallback: line-window chunks, file not dropped | — | file with a syntax error → line-window chunks present | todo |
| REQ-PHUSE-35 | 3 | `.md` only under `spec/` and `docs/` | test_markdown_scope | `spec/state.md`, `docs/guide.md` indexed; `README.md` not | done |
| REQ-PHUSE-36 | 3 | prose chunking: heading chunks, short-section merge, ancestor context, title once | test_prose_chunking | `##`/`###` chunks, `Tiny` merged into parent, context paths unique | done |
| REQ-PHUSE-37 | 3 | anchor aliases findable via symbol lookup | test_anchor_aliases | `REQ-4-2`, `§9.1`, `D-14` resolve to their chunks | done |
| REQ-PHUSE-44 | 3 | qualified symbols for out-of-line member definitions; no kind collision | test_qualified_out_of_line_symbols | `phu::Widget::Widget` as `function`, in-class as `method`, no class/function symbol collision | done |

## §4 Relationships

| ID | § | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-16 | 4 | edge extraction: `inherits`, `has-a`, `uses`, `calls` | test_chunker_edges | `inherits` and `calls` edges from the AST | done |
| REQ-PHUSE-17 | 4 | edge target resolved to a known class, else raw text kept | test_edges_follow_file_changes, test_qualified_out_of_line_symbols | `phu::Rendezvous` resolved; raw `Base` kept | done |
| REQ-PHUSE-18 | 4 | one-hop graph expansion with `via` and score factor 0.5 | test_graph_expansion_adds_related_class | expansion hit for `phu::ChunkStore` carries `via` | done |
| REQ-PHUSE-19 | 4 | `--no-expand` disables expansion | test_hybrid_search_finds_relevant_symbol | `expand=False` → no `via` hits | done |
| REQ-PHUSE-38 | 4 | `contains` edges on the heading hierarchy | test_contains_edges | parent section contains child section | done |

## §5 Query

| ID | § | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-20 | 5 | hybrid FTS5 BM25 + vectors via RRF k=60 | test_hybrid_search_finds_relevant_symbol, test_fts_find_macro | semantic and keyword queries return relevant chunks | done |
| REQ-PHUSE-21 | 5 | output format: hit line fields and `--json` fields | — | CLI hit line `path:line: symbol [kind] score`; `--json` fields present, snippet ≤ 400 chars | todo |
| REQ-PHUSE-22 | 5 | symbol lookup exact or substring | test_sym_lookup | `phu::SemanticIndex::insert` found by exact symbol | done |
| REQ-PHUSE-23 | 5 | exit codes 0/1/2 | — | hit → 0, no hit → 1, error → 2 | todo |
| REQ-PHUSE-24 | 5 | machine-readable `--json`, no prompts, no TTY | — | `--json` output parses; command runs without a TTY | todo |
| REQ-PHUSE-39 | 5 | `--kind code|spec|all` restriction, expansion obeys it | test_kind_filter | `code` excludes `section`, `spec` keeps only `section` | done |
| REQ-PHUSE-30 | 5 | query correction against the index vocabulary, length ≥ 4 | test_query_correction_fixes_typo, test_no_correction_for_known_token, test_natural_word_not_corrected | typo corrected to vocabulary word; known tokens untouched | done |
| REQ-PHUSE-31 | 5 | candidate trigram overlap and Damerau-Levenshtein limits, tie-break | test_correction_respects_distance_limit | token beyond the distance limit not corrected | done |
| REQ-PHUSE-32 | 5 | corrected-only ranking, `corrections` field | test_query_correction_fixes_typo | every result carries the applied corrections | done |
| REQ-PHUSE-33 | 5 | vocabulary from symbols and chunk text, snake_case and camelCase parts | — | vocabulary contains identifier parts; rebuild keeps embeddings | todo |
| REQ-PHUSE-34 | 5 | `--no-correct` opt-out | test_correction_opt_out | corrections absent from results and output | done |

## §6 Embeddings

| ID | § | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-25 | 6 | default model `all-MiniLM-L6-v2`, quantized ONNX, 384 dimensions | — | — | todo |
| REQ-PHUSE-26 | 6 | `phuse setup` downloads tokenizer and model, skips existing files | — | — | todo |
| REQ-PHUSE-27 | 6 | hash-embedder fallback with stderr warning; `--strict` aborts with 2 | — | — | todo |

## §7 Robustness

| ID | § | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-28 | 7 | WAL mode, transactional per-file replacement | — | — | todo |
| REQ-PHUSE-29 | 7 | errors exit 2 or route through the fallback; no silent corruption | — | — | todo |

## §8 Graph export

| ID | § | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-40 | 8 | GraphML export, node ids are chunk ids, `--out` default | test_graphml_export | node and edge counts match the store | done |
| REQ-PHUSE-41 | 8 | node attributes `label`, `kind`, `path`, `line_start`; edge attribute `rel`; key declarations | test_graphml_export | keys `n_label`, `n_kind`, `n_path`, `n_line`, `e_rel` declared and present | done |
| REQ-PHUSE-42 | 8 | export filters and endpoint resolution; external nodes only unfiltered | test_graphml_filters, test_graphml_external_nodes, test_graphml_spec_kind_has_no_externals, test_kind_filter_drops_unresolved_endpoints | kind/rel filters applied, externals dropped under kind filter, `calls` endpoints resolved | done |
