# Test matrix (phuse)

Spec: `docs/spec/` — [docs/spec/README.md](spec/README.md) is the index (wins on conflict). Design decisions: `docs/design/` — [docs/design/README.md](design/README.md) is the index (`D-PHUSE-NN`).

## Conventions

- Section rows cite the spec section anchor (`S-PHUSE-NN`). `grep -n 'S-PHUSE-05' docs/test-matrix.md` finds a block, `grep -n 'REQ-PHUSE-30' docs/test-matrix.md` finds an ID. Do not read this file whole.
- ID format `REQ-PHUSE-NN`. Tests are functions in `tests/test_phuse.py`; run one with `pytest -q -k <name>`. One test may cover several IDs.
- Status: `todo` = test not yet written; `n/t` = not testable (reason). A PR that adds the test sets `todo` → `done`.

## 1. Scope

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-01 | S-PHUSE-01 | `phuse setup` is the only command that accesses the network | tests/test_offline_contract.py::test_cli_commands_run_without_network (socket + urllib blocked) | run every other command with network access blocked | done |
| REQ-PHUSE-02 | S-PHUSE-01 | this repository contains all phuse artifacts | test_repository_contains_all_artifacts | repository layout: `docs/spec/` (one file per section), `docs/design/` (one file per aspect), `src/phuse/`, `tests/` present | done |
| REQ-PHUSE-03 | S-PHUSE-01 | library modules provide the full functionality; CLI is a thin layer | test_library_modules_import_without_cli | import `phuse.store`, `phuse.indexer`, `phuse.query`, `phuse.chunker`, `phuse.embedder`, `phuse.prose`, `phuse.graph` without the CLI | done |
| REQ-PHUSE-04 | S-PHUSE-01 | no network service | — | — | n/t: no service exists by design (D-PHUSE-01) |

## 2. Indexing

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-05 | S-PHUSE-02 | incremental indexing: only changed files, no re-embedding of unchanged files | test_incremental_index_only_changes_changed_files | unchanged repo → `changed=0`, counts equal; one appended file → `changed=1` | done |
| REQ-PHUSE-06 | S-PHUSE-02 | `--full` rebuilds the index for all files | tests/test_offline_contract.py::test_full_reindex_rebuilds_every_file | index, then `--full` → every file re-indexed | done |
| REQ-PHUSE-07 | S-PHUSE-02 | deleted files removed from the index | tests/test_offline_contract.py::test_deleted_file_removed_from_index | delete a source file, re-index → its file row and chunks are gone | done |
| REQ-PHUSE-43 | S-PHUSE-04 | edge lifecycle: edges replaced per file, stale edges removed | test_edges_follow_file_changes | drop the `inherits` base, re-index → old edge gone, `has-a` edge kept | done |
| REQ-PHUSE-08 | S-PHUSE-02 | file selection: C/C++ extensions, `.md` under `spec/`/`docs/`, exclusions | test_index_skips_gitignore_and_build | `src/index.cpp` indexed; `build/` excluded via `.gitignore` | done |
| REQ-PHUSE-09 | S-PHUSE-02 | index at `~/.cache/phuse/indexes/<repo-hash>.db` | test_default_db_path | index a repo, db file exists outside the repo at the hashed path | done |

## 3. Chunking

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-10 | S-PHUSE-03 | chunks follow symbol boundaries | test_chunker_extracts_symbols | `phu::ChunkStore` as `class`, `phu::SemanticIndex::insert` as `method` | done |
| REQ-PHUSE-11 | S-PHUSE-03 | doc comment attaches to the following definition | test_chunker_attaches_doc_comments | doc comments present on both class chunks | done |
| REQ-PHUSE-12 | S-PHUSE-03 | embedding text order: doc comment, context, symbol, signature, body | test_embed_text_order | chunk text starts with the doc comment, then context, symbol, signature, body | done |
| REQ-PHUSE-13 | S-PHUSE-03 | functions above 2000 characters split into `symbol#i/n` part chunks | test_large_function_split_into_numbered_parts | function over the size limit → numbered part chunks | done |
| REQ-PHUSE-14 | S-PHUSE-03 | small declarations merged into one preamble chunk | test_small_declarations_merge_into_preamble | macros and one-line declarations form one preamble chunk | done |
| REQ-PHUSE-15 | S-PHUSE-03 | parse-error fallback: line-window chunks, file not dropped | test_parse_error_falls_back_to_line_windows | file with a syntax error → line-window chunks present | done |
| REQ-PHUSE-35 | S-PHUSE-09 | `.md` only under `spec/` and `docs/` | test_markdown_scope | `spec/state.md`, `docs/guide.md` indexed; `README.md` not | done |
| REQ-PHUSE-36 | S-PHUSE-09 | prose chunking: heading chunks, short-section merge, ancestor context, title once | test_prose_chunking | `##`/`###` chunks, `Tiny` merged into parent, context paths unique | done |
| REQ-PHUSE-37 | S-PHUSE-09 | anchor aliases findable via symbol lookup | test_anchor_aliases, test_legacy_short_form_produces_no_alias | `S-LANES-01`, `REQ-LANES-03`, `D-LANES-14` resolve to their chunks; `D-14` produces no alias | done |
| REQ-PHUSE-44 | S-PHUSE-03 | qualified symbols for out-of-line member definitions; no kind collision | test_qualified_out_of_line_symbols | `phu::Widget::Widget` as `function`, in-class as `method`, no class/function symbol collision | done |

## 4. Relationships

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-16 | S-PHUSE-04 | edge extraction: `inherits`, `has-a`, `uses`, `calls` | test_chunker_edges | `inherits` and `calls` edges from the AST | done |
| REQ-PHUSE-17 | S-PHUSE-04 | edge target resolved to a known class, else raw text kept | test_edges_follow_file_changes, test_qualified_out_of_line_symbols | `phu::Rendezvous` resolved; raw `Base` kept | done |
| REQ-PHUSE-18 | S-PHUSE-04 | one-hop graph expansion with `via` and score factor 0.5 | test_graph_expansion_adds_related_class | expansion hit for `phu::ChunkStore` carries `via` | done |
| REQ-PHUSE-19 | S-PHUSE-04 | `--no-expand` disables expansion | test_hybrid_search_finds_relevant_symbol | `expand=False` → no `via` hits | done |
| REQ-PHUSE-38 | S-PHUSE-04 | `contains` edges on the heading hierarchy | test_contains_edges | parent section contains child section | done |

## 5. Query

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-20 | S-PHUSE-05 | hybrid FTS5 BM25 + vectors via RRF k=60 | test_hybrid_search_finds_relevant_symbol, test_fts_find_macro | semantic and keyword queries return relevant chunks | done |
| REQ-PHUSE-21 | S-PHUSE-05 | output format: hit line fields and `--json` fields | tests/test_cli_contract.py::test_q_json_output_contract, test_q_human_output_format | CLI hit line `path:line: symbol [kind] score`; `--json` fields present, snippet ≤ 400 chars | done |
| REQ-PHUSE-22 | S-PHUSE-05 | symbol lookup exact or substring | test_sym_lookup | `phu::SemanticIndex::insert` found by exact symbol | done |
| REQ-PHUSE-23 | S-PHUSE-05 | exit codes 0/1/2 | tests/test_cli_contract.py::test_exit_code_hit/no_hits/error | hit → 0, no hit → 1, error → 2 | done |
| REQ-PHUSE-24 | S-PHUSE-05 | machine-readable `--json`, no prompts, no TTY | tests/test_cli_contract.py::test_json_machine_readable_without_tty (stdin=DEVNULL) | `--json` output parses; command runs without a TTY | done |
| REQ-PHUSE-39 | S-PHUSE-05 | `--kind code/spec/all` restriction, expansion obeys it | test_kind_filter | `code` excludes `section`, `spec` keeps only `section` | done |
| REQ-PHUSE-30 | S-PHUSE-10 | query correction against the index vocabulary, length ≥ 4 | test_query_correction_fixes_typo, test_no_correction_for_known_token, test_natural_word_not_corrected | typo corrected to vocabulary word; known tokens untouched | done |
| REQ-PHUSE-31 | S-PHUSE-10 | candidate trigram overlap and Damerau-Levenshtein limits, tie-break | test_correction_respects_distance_limit | token beyond the distance limit not corrected | done |
| REQ-PHUSE-32 | S-PHUSE-10 | corrected-only ranking, `corrections` field | test_query_correction_fixes_typo | every result carries the applied corrections | done |
| REQ-PHUSE-33 | S-PHUSE-10 | vocabulary from symbols and chunk text, snake_case and camelCase parts | test_vocabulary_contains_identifier_parts, test_rebuild_vocab_keeps_embeddings | vocabulary contains identifier parts; rebuild keeps embeddings | done |
| REQ-PHUSE-34 | S-PHUSE-10 | `--no-correct` opt-out | test_correction_opt_out | corrections absent from results and output | done |

## 6. Embeddings

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-25 | S-PHUSE-06 | default model `all-MiniLM-L6-v2`, quantized ONNX, 384 dimensions | tests/test_model.py::test_default_model_contract, tests/test_packaging.py::test_core_dependencies_load_the_default_model, test_real_model_is_minilm_384_normalized (skipif without model) | — | done |
| REQ-PHUSE-26 | S-PHUSE-06 | `phuse setup` downloads tokenizer and model, skips existing files | tests/test_model.py::test_setup_skips_existing_files, test_setup_downloads_missing_files; CI: phuse setup + cache step | — | done |
| REQ-PHUSE-27 | S-PHUSE-06 | hash-embedder fallback with stderr warning; `--strict` aborts with 2 | tests/test_cli_contract.py::test_hash_fallback_warns, test_strict_aborts_without_model | — | done |

## 7. Robustness

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-28 | S-PHUSE-07 | WAL mode, transactional per-file replacement | tests/test_cli_contract.py::test_store_wal_allows_concurrent_reader | — | done |
| REQ-PHUSE-29 | S-PHUSE-07 | errors exit 2 or route through the fallback; no silent corruption | tests/test_cli_contract.py::test_index_failure_keeps_prior_state; error exit 2 via main() catch | — | done |

## 8. Graph export

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-40 | S-PHUSE-08 | GraphML export, node ids are chunk ids, `--out` default | test_graphml_export | node and edge counts match the store | done |
| REQ-PHUSE-41 | S-PHUSE-08 | node attributes `label`, `kind`, `path`, `line_start`; edge attribute `rel`; key declarations | test_graphml_export | keys `n_label`, `n_kind`, `n_path`, `n_line`, `e_rel` declared and present | done |
| REQ-PHUSE-42 | S-PHUSE-08 | export filters and endpoint resolution; external nodes only unfiltered | test_graphml_filters, test_graphml_external_nodes, test_graphml_spec_kind_has_no_externals, test_kind_filter_drops_unresolved_endpoints | kind/rel filters applied, externals dropped under kind filter, `calls` endpoints resolved | done |

## 9. Python support

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-PHUSE-45 | S-PHUSE-02 | `.py` indexed via the Python chunker; `__pycache__` excluded | tests/test_python_chunker.py::test_python_file_selection | index a Python repo: `.py` files in `files`; `__pycache__/*.py` absent; no line-window chunks for `.py` | done |
| REQ-PHUSE-46 | S-PHUSE-03 | Python symbol boundaries and `::`-qualified symbols | tests/test_python_chunker.py::test_python_symbol_boundaries | `Store` class in `src/phuse/store.py` → symbol `src::phuse::store::Store`; method and top-level function symbols qualified likewise; no `window` chunks | done |
| REQ-PHUSE-47 | S-PHUSE-03 | docstrings attach as doc comments | tests/test_python_chunker.py::test_python_docstrings | class, method, and function chunks carry their docstrings in `doc_comment` | done |
| REQ-PHUSE-48 | S-PHUSE-03 | module docstring + imports form the preamble chunk | tests/test_python_chunker.py::test_python_preamble | one `preamble` chunk per `.py` file containing the module docstring and import statements | done |
| REQ-PHUSE-49 | S-PHUSE-03 | decorators in the signature, symbol unchanged | tests/test_python_chunker.py::test_python_decorators | `@staticmethod`-decorated method: decorator text in `signature`, symbol equals the undecorated form | done |
| REQ-PHUSE-50 | S-PHUSE-03 | Python edges `inherits`, `calls`, `uses` | tests/test_python_chunker.py::test_python_edges | subclass edge `inherits`; method calling another class → `calls` edge; function referencing a class → `uses` edge | done |
