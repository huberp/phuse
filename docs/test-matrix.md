---
managed: convention
desc: "Matrix linking requirements, sections, tests, scenarios, and status"
see: "docs/test-matrix.md#conventions"
---

# Test matrix (phuse)

Spec: `docs/spec/` — [docs/spec/Spec-Index.md](spec/Spec-Index.md) is the index (wins on conflict). Design decisions: `docs/design/` — [docs/design/Design-Index.md](design/Design-Index.md) is the index (`D-<PROJECT>-<NN>`).

## Conventions

- Section rows cite the spec section anchor (`S-<ASPECT>-<NN>`). `grep -n 'S-QUERY-1' docs/test-matrix.md` finds a block, `grep -n 'REQ-CORRECTION-1' docs/test-matrix.md` finds an ID. Do not read this file whole.
- ID format `REQ-<ASPECT>-<NN>`. Tests are functions under `tests/`; run one with `pytest -q -k <name>`. One test may cover several IDs. Every test a `done` row names carries a comment directly above it, `# tests: REQ-<ASPECT>-<NN>, ...` (any comment opener, D-PHUSE-43), naming every REQ whose row lists it.
- Status: `done` = test exists; `n/t` = not testable (reason). A `todo` row fails the drift check (D-PHUSE-40); write the test first and add the row as `done` with it.
- `scripts/check_drift.py` enforces this matrix against the spec and the tests in CI: every row ID is a defined REQ, every REQ has a row, the Section cell is the owning section, every `done` row names an existing test, every `S`/`D` anchor appears in its index, every named test's `tests:` comment and the row agree both ways, and the `REQ-<ASPECT>-1 to N` range in `docs/spec/Spec-Index.md` equals the section's requirement count.

## 1. Scope

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-SCOPE-1 | S-SCOPE-1 | `phuse setup` is the only command that accesses the network | tests/test_offline_contract.py::test_cli_commands_run_without_network (socket + urllib blocked) | run every other command with network access blocked | done |
| REQ-SCOPE-2 | S-SCOPE-1 | this repository contains all phuse artifacts | test_repository_contains_all_artifacts, test_checks_share_spec_and_design_directories, test_code_files_cover_src_and_scripts, test_decision_prefix_derives_from_project_id | repository layout: `docs/spec/` (one file per section), `docs/design/` (one file per aspect), `src/phuse/`, `tests/` present; anchor, drift and store checks follow shared directories; coverage scans `src/` and `scripts/` only; decision prefix derives from `project_id` | done |
| REQ-SCOPE-3 | S-SCOPE-1 | library modules provide the full functionality; CLI is a thin layer | test_library_modules_import_without_cli | import `phuse.store`, `phuse.indexer`, `phuse.query`, `phuse.chunker`, `phuse.embedder`, `phuse.prose`, `phuse.graph` without the CLI | done |
| REQ-SCOPE-4 | S-SCOPE-1 | no network service | — | — | n/t: no service exists by design (D-PHUSE-1) |

## 2. Indexing

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-INDEXING-1 | S-INDEXING-1 | incremental indexing: only changed files, no re-embedding of unchanged files | test_incremental_index_only_changes_changed_files | unchanged repo → `changed=0`, counts equal; one appended file → `changed=1` | done |
| REQ-INDEXING-2 | S-INDEXING-1 | `--full` rebuilds the index for all files | tests/test_offline_contract.py::test_full_reindex_rebuilds_every_file | index, then `--full` → every file re-indexed | done |
| REQ-INDEXING-3 | S-INDEXING-1 | deleted files removed from the index | tests/test_offline_contract.py::test_deleted_file_removed_from_index | delete a source file, re-index → its file row and chunks are gone | done |
| REQ-RELATIONSHIPS-6 | S-RELATIONSHIPS-1 | edge lifecycle: edges replaced per file, stale edges removed | test_edges_follow_file_changes, test_serves_edges_follow_design_index_changes | drop the `inherits` base, re-index → old edge gone, `has-a` edge kept; edited or deleted Design-Index replaces its `serves` edges | done |
| REQ-INDEXING-4 | S-INDEXING-1 | file selection: C/C++ extensions, `.md` under `spec/`/`docs/`, exclusions | test_index_skips_gitignore_and_build | `src/index.cpp` indexed; `build/` excluded via `.gitignore` | done |
| REQ-INDEXING-5 | S-INDEXING-1 | index at `~/.cache/phuse/indexes/<repo-hash>.db` | test_default_db_path | index a repo, db file exists outside the repo at the hashed path | done |

## 3. Chunking

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-CHUNKING-1 | S-CHUNKING-1 | chunks follow symbol boundaries | test_chunker_extracts_symbols | `phu::ChunkStore` as `class`, `phu::SemanticIndex::insert` as `method` | done |
| REQ-CHUNKING-2 | S-CHUNKING-1 | doc comment attaches to the following definition | test_chunker_attaches_doc_comments | doc comments present on both class chunks | done |
| REQ-CHUNKING-3 | S-CHUNKING-1 | embedding text order: doc comment, context, symbol, signature, body | test_embed_text_order | chunk text starts with the doc comment, then context, symbol, signature, body | done |
| REQ-CHUNKING-4 | S-CHUNKING-1 | functions above 2000 characters split into `symbol#i/n` part chunks | test_large_function_split_into_numbered_parts | function over the size limit → numbered part chunks | done |
| REQ-CHUNKING-5 | S-CHUNKING-1 | small declarations merged into one preamble chunk | test_small_declarations_merge_into_preamble | macros and one-line declarations form one preamble chunk | done |
| REQ-CHUNKING-6 | S-CHUNKING-1 | parse-error fallback: line-window chunks, file not dropped | test_parse_error_falls_back_to_line_windows | file with a syntax error → line-window chunks present | done |
| REQ-PROSE-1 | S-PROSE-1 | `.md` only under `spec/` and `docs/` | test_markdown_scope | `spec/state.md`, `docs/guide.md` indexed; `README.md` not | done |
| REQ-PROSE-2 | S-PROSE-1 | prose chunking: heading chunks, short-section merge except anchor headings, ancestor context, title once | test_prose_chunking, test_anchor_heading_sections_stand_alone | `##`/`###` chunks, `Tiny` merged into parent, anchor-heading sections stand alone regardless of length, context paths unique | done |
| REQ-PROSE-3 | S-PROSE-1 | anchor aliases findable via symbol lookup | test_anchor_aliases, test_legacy_short_form_produces_no_alias, test_prose_aliases_occur_in_chunk_text, test_prose_aliases_exclude_emitted_child_sections, test_citation_endpoints_use_definition | aliases match chunk text, not separately emitted child text; `phuse sym` finds mentions and definitions; `D-14` produces no alias (D-PHUSE-18) | done |
| REQ-CHUNKING-7 | S-CHUNKING-1 | qualified symbols for out-of-line member definitions; no kind collision | test_qualified_out_of_line_symbols | `phu::Widget::Widget` as `function`, in-class as `method`, no class/function symbol collision | done |

## 4. Relationships

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-RELATIONSHIPS-1 | S-RELATIONSHIPS-1 | edge extraction: `inherits`, `has-a`, `uses`, `calls` | test_chunker_edges | `inherits` and `calls` edges from the AST | done |
| REQ-RELATIONSHIPS-2 | S-RELATIONSHIPS-1 | edge target resolved to a known class, else raw text kept | test_edges_follow_file_changes, test_qualified_out_of_line_symbols, test_ambiguous_edge_target_keeps_raw_text | `phu::Rendezvous` resolved; raw `Base` kept; a name matching two classes keeps its raw text, no edge to either; a qualified name resolves exactly | done |
| REQ-RELATIONSHIPS-3 | S-RELATIONSHIPS-1 | one-hop graph expansion with `via` and score factor 0.5 | test_graph_expansion_adds_related_class, test_serves_edges_expand_both_ways | expansion hit for `phu::ChunkStore` carries `via`; `serves` expands decision to requirement and back | done |
| REQ-RELATIONSHIPS-4 | S-RELATIONSHIPS-1 | `--no-expand` disables expansion | test_hybrid_search_finds_relevant_symbol | `expand=False` → no `via` hits | done |
| REQ-RELATIONSHIPS-5 | S-RELATIONSHIPS-1 | `contains` edges on the heading hierarchy | test_contains_edges | parent section contains child section | done |
| REQ-RELATIONSHIPS-7 | S-RELATIONSHIPS-1 | `implements`/`tests` edges from citation comments to anchors, expanded both ways | test_citation_comments_become_edges, test_citation_edges_expand_both_ways, test_citation_edges_follow_file_changes, test_citation_edges_export_without_external_nodes, test_citation_endpoints_use_definition, test_citation_targets_without_unique_definition | stored anchor survives missing or duplicate definitions; expansion uses the unique definition in both directions; mentions do not expand; edge removed with the comment | done |
| REQ-RELATIONSHIPS-8 | S-RELATIONSHIPS-1 | citation comments inside fixture blocks or carrying the marker produce no edge; marker text outside comment lines keeps citations | test_marker_text_outside_comments_keeps_citations, test_fixture_block_suppresses_citations, test_marked_citation_comment_emits_no_edge | docstring and string-literal markers; `#` and `//` blocks; citation after a closed block | done |
| REQ-RELATIONSHIPS-9 | S-RELATIONSHIPS-1 | Design-Index decision rows become `serves` edges between resolved definitions, expanded both ways | test_decision_rows_become_serves_edges, test_serves_edges_follow_design_index_changes, test_serves_edges_export_between_definitions, test_serves_edges_expand_both_ways, test_serves_expansion_obeys_kind_filter | ranges expand; escaped pipes in the summary cell; non-decision rows, other files, and `S-` anchors yield nothing; unresolved endpoints dropped without external nodes; Design-Index hub gets no `via` | done |

## 5. Query

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-QUERY-1 | S-QUERY-1 | hybrid FTS5 BM25 + vectors via RRF k=60 | test_hybrid_search_finds_relevant_symbol, test_fts_find_macro, tests/test_phuse.py::test_fts_terms_are_or_joined_prefixes_not_syntax | semantic and keyword queries return relevant chunks; prefixes, operator words and stray quotes still reach the FTS ranking | done |
| REQ-QUERY-2 | S-QUERY-1 | output format: hit line fields and `--json` fields | tests/test_cli_contract.py::test_q_json_output_contract, test_q_human_output_format | CLI hit line `path:line: symbol [kind] score`; `--json` fields present, snippet ≤ 400 chars | done |
| REQ-QUERY-3 | S-QUERY-1 | symbol lookup exact or substring | test_sym_lookup | `phu::SemanticIndex::insert` found by exact symbol | done |
| REQ-QUERY-4 | S-QUERY-1 | exit codes 0/1/2 | tests/test_cli_contract.py::test_exit_code_hit/no_hits/error | hit → 0, no hit → 1, error → 2 | done |
| REQ-QUERY-5 | S-QUERY-1 | machine-readable `--json`, no prompts, no TTY | tests/test_cli_contract.py::test_json_machine_readable_without_tty (stdin=DEVNULL) | `--json` output parses; command runs without a TTY | done |
| REQ-QUERY-6 | S-QUERY-1 | `--kind code/spec/all` restriction, expansion obeys it | test_kind_filter, test_serves_expansion_obeys_kind_filter | `code` excludes `section`, `spec` keeps only `section`; anchor-edge expansion obeys it | done |
| REQ-QUERY-7 | S-QUERY-1 | every result carries raw cosine `sim` in human output and `--json`, in [-1, 1] | tests/test_cli_contract.py::test_results_carry_raw_cosine_sim | `q` hit line contains `sim=`; `--json` results carry `sim` within bounds | done |
| REQ-QUERY-8 | S-QUERY-1 | full-text-matched results bypass the similarity threshold | tests/test_cli_contract.py::test_fts_hits_bypass_min_sim | exact symbol query with `--min-sim 0.99` still returns the FTS-matched chunk | done |
| REQ-QUERY-9 | S-QUERY-1 | vector-only results below `--min-sim` dropped; default active; none left → rc 1 | tests/test_cli_contract.py::test_min_sim_filters_noise | gibberish query → rc 1 with default threshold; `--min-sim 0` restores hits | done |
| REQ-QUERY-10 | S-QUERY-1 | top-10 query over 50,000 chunks returns in at most 500 ms (median of 3 calls, embedder load excluded) | tests/test_performance.py::test_top_ten_query_over_fifty_thousand_chunks_is_within_the_budget | 50,000-chunk store → median query time ≤ 500 ms | done |
| REQ-CORRECTION-1 | S-CORRECTION-1 | query correction against the index vocabulary, length ≥ 4 | test_query_correction_fixes_typo, test_no_correction_for_known_token, test_natural_word_not_corrected | typo corrected to vocabulary word; known tokens untouched | done |
| REQ-CORRECTION-2 | S-CORRECTION-1 | candidate trigram overlap and Damerau-Levenshtein limits, tie-break | test_correction_respects_distance_limit | token beyond the distance limit not corrected | done |
| REQ-CORRECTION-3 | S-CORRECTION-1 | corrected-only ranking, `corrections` field | test_query_correction_fixes_typo | every result carries the applied corrections | done |
| REQ-CORRECTION-4 | S-CORRECTION-1 | vocabulary from symbols and chunk text, snake_case and camelCase parts | test_vocabulary_contains_identifier_parts, test_rebuild_vocab_keeps_embeddings | vocabulary contains identifier parts; rebuild keeps embeddings | done |
| REQ-CORRECTION-5 | S-CORRECTION-1 | `--no-correct` opt-out | test_correction_opt_out | corrections absent from results and output | done |

## 6. Embeddings

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-EMBEDDINGS-1 | S-EMBEDDINGS-1 | default model `all-MiniLM-L6-v2`, quantized ONNX, 384 dimensions | tests/test_model.py::test_default_model_contract, tests/test_packaging.py::test_core_dependencies_load_the_default_model, test_real_model_is_minilm_384_normalized (skipif without model) | — | done |
| REQ-EMBEDDINGS-2 | S-EMBEDDINGS-1 | `phuse setup` downloads tokenizer and model, skips existing files | tests/test_model.py::test_setup_skips_existing_files, test_setup_downloads_missing_files; CI: phuse setup + cache step | — | done |
| REQ-EMBEDDINGS-3 | S-EMBEDDINGS-1 | hash-embedder fallback with stderr warning; `--strict` aborts with 2 | tests/test_cli_contract.py::test_hash_fallback_warns, test_strict_aborts_without_model | — | done |

## 7. Robustness

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-ROBUSTNESS-1 | S-ROBUSTNESS-1 | WAL mode, transactional per-file replacement | tests/test_cli_contract.py::test_store_wal_allows_concurrent_reader | — | done |
| REQ-ROBUSTNESS-2 | S-ROBUSTNESS-1 | errors exit 2 or route through the fallback; no silent corruption | tests/test_cli_contract.py::test_index_failure_keeps_prior_state; error exit 2 via main() catch | — | done |

## 8. Graph export

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-GRAPHEXPORT-1 | S-GRAPHEXPORT-1 | GraphML export, chunk node ids are chunk ids, `--out` default | test_graphml_export | node and edge counts match the GraphML document and store projection | done |
| REQ-GRAPHEXPORT-2 | S-GRAPHEXPORT-1 | node attributes `label`, `kind`, `path`, `line_start`; chunk label is symbol; edge attribute `rel`; key declarations | test_graphml_export | keys `n_label`, `n_kind`, `n_path`, `n_line`, `e_rel` declared and present | done |
| REQ-GRAPHEXPORT-3 | S-GRAPHEXPORT-1 | export filters and endpoint resolution group | test_graphml_filters, test_graphml_external_nodes, test_graphml_spec_kind_has_no_externals, test_kind_filter_drops_unresolved_endpoints | kind/rel filters applied, externals dropped under kind filter, `calls` endpoints resolved | done |
| REQ-GRAPHEXPORT-4 | S-GRAPHEXPORT-1 | kind filter restricts chunk nodes | test_graphml_filters | kind filter restricts chunk nodes while file nodes follow exported chunk paths | done |
| REQ-GRAPHEXPORT-5 | S-GRAPHEXPORT-1 | relation filter restricts exported edges | test_graphml_filters | relation filter restricts exported edges | done |
| REQ-GRAPHEXPORT-6 | S-GRAPHEXPORT-1 | endpoint resolution | test_graphml_endpoint_resolution_lowest_id, test_citation_endpoints_use_definition, test_citation_targets_without_unique_definition, test_serves_edges_export_between_definitions | ordinary symbols use lowest id; citation targets and `serves` endpoints match query expansion and never create external nodes | done |
| REQ-GRAPHEXPORT-7 | S-GRAPHEXPORT-1 | edges to kind-excluded chunks are dropped | test_graphml_kind_filter_drops_excluded_chunk_edges, test_citation_endpoints_use_definition, test_serves_edges_export_between_definitions | ordinary, citation, and `serves` edges to excluded chunks are dropped | done |
| REQ-GRAPHEXPORT-8 | S-GRAPHEXPORT-1 | unresolved `calls` endpoints are dropped | test_graphml_external_nodes | unresolved `calls` endpoints dropped | done |
| REQ-GRAPHEXPORT-9 | S-GRAPHEXPORT-1 | external nodes are created without kind filter | test_graphml_external_nodes | external nodes created without kind filter | done |
| REQ-GRAPHEXPORT-10 | S-GRAPHEXPORT-1 | external nodes are dropped under kind filter | test_graphml_spec_kind_has_no_externals, test_kind_filter_drops_unresolved_endpoints | externals dropped under kind filter | done |
| REQ-GRAPHEXPORT-11 | S-GRAPHEXPORT-1 | external node attributes are `label`, empty `path`, `line_start` 0 | test_graphml_external_node_attributes_and_references | external label, empty path, line_start 0 | done |
| REQ-GRAPHEXPORT-12 | S-GRAPHEXPORT-1 | external nodes exist only when referenced | test_graphml_external_node_attributes_and_references | external nodes only when referenced | done |
| REQ-GRAPHEXPORT-13 | S-GRAPHEXPORT-1 | file nodes for exported chunk paths | test_graphml_export, test_graphml_filters | one file node per exported chunk path, including kind-filtered exports | done |
| REQ-GRAPHEXPORT-14 | S-GRAPHEXPORT-1 | `chunk-of` edges from chunks to file nodes unless filtered | test_graphml_export, test_graphml_filters | each unfiltered chunk node links to its file node; `--rel` can exclude `chunk-of` | done |
| REQ-GRAPHEXPORT-15 | S-GRAPHEXPORT-1 | no persisted file graph | test_graphml_file_graph_has_no_side_effects | SQLite dump remains unchanged by export | done |
| REQ-GRAPHEXPORT-16 | S-GRAPHEXPORT-1 | no query impact from file nodes or `chunk-of` | test_graphml_file_graph_has_no_side_effects | query results and corrections remain unchanged after export | done |
| REQ-GRAPHEXPORT-17 | S-GRAPHEXPORT-1 | PCA layout is opt-in through `--layout pca` | test_graph_pca_layout_option, test_graphml_pca_layout_coordinates_and_centroids | PCA coordinates only when requested | done |
| REQ-GRAPHEXPORT-18 | S-GRAPHEXPORT-1 | PCA fit uses all indexed embeddings regardless of filters | test_graphml_pca_fit_ignores_kind_filter | fit set is independent of `--kind` and `--rel` | done |
| REQ-GRAPHEXPORT-19 | S-GRAPHEXPORT-1 | PCA centers columns and computes SVD | test_graphml_pca_layout_coordinates_and_centroids | centered embedding matrix | done |
| REQ-GRAPHEXPORT-20 | S-GRAPHEXPORT-1 | first two components ordered by singular value | test_graphml_pca_layout_coordinates_and_centroids | component selection and order | done |
| REQ-GRAPHEXPORT-21 | S-GRAPHEXPORT-1 | component signs are normalized deterministically | test_graphml_pca_layout_coordinates_and_centroids | sign and tie-breaking rule | done |
| REQ-GRAPHEXPORT-22 | S-GRAPHEXPORT-1 | chunk coordinates use the PCA projection | test_graphml_pca_layout_coordinates_and_centroids | chunk `x` and `y` values | done |
| REQ-GRAPHEXPORT-23 | S-GRAPHEXPORT-1 | exported nodes carry numeric `x` and `y` attributes | test_graphml_pca_layout_coordinates_and_centroids | GraphML coordinate attributes | done |
| REQ-GRAPHEXPORT-24 | S-GRAPHEXPORT-1 | file coordinates are the exported-chunk centroid | test_graphml_pca_layout_coordinates_and_centroids | mean of chunks with the same path | done |
| REQ-GRAPHEXPORT-25 | S-GRAPHEXPORT-1 | external coordinates are the adjacent-chunk centroid | test_graphml_pca_layout_coordinates_and_centroids | mean of adjacent exported chunks | done |
| REQ-GRAPHEXPORT-26 | S-GRAPHEXPORT-1 | deterministic grid fallback for nodes without coordinates | test_graphml_pca_layout_fallback_is_deterministic | sorted row-major grid placement | done |
| REQ-GRAPHEXPORT-27 | S-GRAPHEXPORT-1 | degenerate PCA input uses grid fallback | test_graphml_pca_degenerate_input_uses_grid | zero/one row, rank below two, or equal leading singular values | done |
| REQ-GRAPHEXPORT-28 | S-GRAPHEXPORT-1 | repeated exports produce identical coordinates | test_graphml_pca_layout_fallback_is_deterministic | reproducibility | done |
| REQ-GRAPHEXPORT-29 | S-GRAPHEXPORT-1 | PCA layout is not persisted | test_graphml_pca_layout_has_no_side_effects | SQLite remains unchanged | done |
| REQ-GRAPHEXPORT-30 | S-GRAPHEXPORT-1 | PCA layout does not change queries | test_graphml_pca_layout_has_no_side_effects | query results remain unchanged | done |
| REQ-GRAPHEXPORT-31 | S-GRAPHEXPORT-1 | every edge carries `weight`, declared GraphML `double` | test_graphml_export | key `e_weight` declared for edges and present on every edge | done |
| REQ-GRAPHEXPORT-32 | S-GRAPHEXPORT-1 | edges other than `similar` carry `weight` 1 | test_graphml_export, test_graphml_similarity_threshold | stored and `chunk-of` edges weigh 1, with and without `--similar` | done |

## 9. Python support

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-INDEXING-6 | S-INDEXING-1 | `.py` indexed via the Python chunker; `__pycache__` excluded | tests/test_python_chunker.py::test_python_file_selection | index a Python repo: `.py` files in `files`; `__pycache__/*.py` absent; no line-window chunks for `.py` | done |
| REQ-INDEXING-7 | S-INDEXING-1 | repository-relative keys use `/` separators | tests/test_python_chunker.py::test_python_file_selection | nested key is `src/store.py`; its symbol is `src::store::ChunkStore`; unchanged file is neither stale nor re-indexed | done |
| REQ-CHUNKING-8 | S-CHUNKING-1 | Python symbol boundaries and `::`-qualified symbols | tests/test_python_chunker.py::test_python_symbol_boundaries | `Store` class in `src/phuse/store.py` → symbol `src::phuse::store::Store`; method and top-level function symbols qualified likewise; no `window` chunks | done |
| REQ-CHUNKING-9 | S-CHUNKING-1 | docstrings attach as doc comments | tests/test_python_chunker.py::test_python_docstrings | class, method, and function chunks carry their docstrings in `doc_comment` | done |
| REQ-CHUNKING-10 | S-CHUNKING-1 | module docstring + imports form the preamble chunk | tests/test_python_chunker.py::test_python_preamble | one `preamble` chunk per `.py` file containing the module docstring and import statements | done |
| REQ-CHUNKING-11 | S-CHUNKING-1 | decorators in the signature, symbol unchanged | tests/test_python_chunker.py::test_python_decorators | `@staticmethod`-decorated method: decorator text in `signature`, symbol equals the undecorated form | done |
| REQ-CHUNKING-12 | S-CHUNKING-1 | Python edges `inherits`, `calls`, `uses` | tests/test_python_chunker.py::test_python_edges | subclass edge `inherits`; method calling another class → `calls` edge; function referencing a class → `uses` edge | done |
| REQ-CHUNKING-13 | S-CHUNKING-1 | C++ doc comments omit `implements:`/`tests:` lines | test_cpp_citation_lines_stay_out_of_embedded_text, test_cpp_citation_lines_stay_out_of_fts | embed text and doc comment equal with and without the citation lines | done |
| REQ-CHUNKING-14 | S-CHUNKING-1 | a C++ or Python file of at most 1 MB is chunked in at most 1 s (median of 3 calls) | tests/test_performance.py::test_one_megabyte_file_is_chunked_within_the_budget | 1 MB generated C++ and Python files → median chunking time ≤ 1 s | done |

## 10. Model selection

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-MODELSELECTION-1 | S-MODELSELECTION-1 | registry maps name → tokenizer, quantized ONNX, dimension; contains `all-MiniLM-L6-v2` and `bge-small-en-v1.5` | tests/test_model.py::test_model_registry_contains_defaults | registry resolves both names to 384 dimensions and download URLs | done |
| REQ-MODELSELECTION-2 | S-MODELSELECTION-1 | default model stays `all-MiniLM-L6-v2`; commands without `--model` unchanged | tests/test_model.py::test_default_model_unchanged | fresh setup without `--model` loads MiniLM; embedder dim = 384 | done |
| REQ-MODELSELECTION-3 | S-MODELSELECTION-1 | `phuse setup --model <name>` downloads into `~/.cache/phuse/models/<name>/`; unknown name → exit 2 + known names on stderr | tests/test_model.py::test_setup_model_by_name | `setup --model bge-small-en-v1.5` fetches files under the name dir; `setup --model nope` → rc 2, stderr lists registry names | done |
| REQ-MODELSELECTION-4 | S-MODELSELECTION-1 | selected model persists across invocations | tests/test_model.py::test_selected_model_persists | select `bge-small-en-v1.5` in one invocation; a second invocation embeds with it without re-selection | done |
| REQ-MODELSELECTION-5 | S-MODELSELECTION-1 | vectors are model-bound: cross-model query/index fails rc 2 and instructs `phuse index --full` | tests/test_model.py::test_store_rejects_foreign_model_vectors | index with MiniLM, switch selection to `bge-small-en-v1.5`, query → rc 2, stderr names `phuse index --full` | done |

## 11. Agent tool

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-AGENTTOOL-1 | S-AGENTTOOL-1 | `phuse mcp` runs an MCP stdio server per spec 2026-07-28; server lives in optional extra `phuse[mcp]` | tests/test_mcp_server.py::test_mcp_server_lists_five_tools | initialize + tools/list over stdio returns the five tools; core install imports without `mcp` | done |
| REQ-AGENTTOOL-2 | S-AGENTTOOL-1 | five tools mapping CLI flags to `--json` structures; exit 0/1/2 → result/empty/error | tests/test_mcp_server.py::test_mcp_search_tool_returns_json, tests/test_mcp_server.py::test_mcp_symbol_status_index_graph | `search` returns result dicts; `graph` returns the written path | done |
| REQ-AGENTTOOL-3 | S-AGENTTOOL-1 | index-on-read: `search`/`symbol` refresh incrementally; opt-out; `status` reports staleness count | tests/test_mcp_server.py::test_mcp_index_on_read_refreshes | edit a file after indexing, `search` reflects it; `refresh: false` keeps staleness; `status` reports count | done |
| REQ-AGENTTOOL-4 | S-AGENTTOOL-1 | no-hits distinguishable from errors; exit 2 not masked | tests/test_mcp_server.py::test_mcp_error_surfaces_stderr | bad `--db` path → tool error with stderr text; gibberish query → empty result | done |
| REQ-AGENTTOOL-5 | S-AGENTTOOL-1 | tool descriptions state purpose, score vs. sim, no-hits semantics, consistent with the guide | tests/test_mcp_server.py::test_mcp_tool_descriptions | tools/list descriptions mention score/sim distinction and no-hits meaning | done |
| REQ-AGENTTOOL-6 | S-AGENTTOOL-1 | client setup documented for Copilot, Claude Code, Mistral Studio in `docs/agent-tool.md`, linked from README | tests/test_mcp_server.py::test_agent_tool_docs_exist | all three client sections present; README links the file | done |
| REQ-AGENTTOOL-7 | S-AGENTTOOL-1 | server behaves identically for every MCP client; no client detection or special-casing by any means | tests/test_mcp_server.py::test_mcp_server_client_neutral | server code carries no client references (source scan); identical responses for an anonymous client | done |

## 12. Graph clustering

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-GRAPHCLUSTERING-1 | S-GRAPHCLUSTERING-1 | clustering layout is opt-in through `--layout clustering` | test_graph_clustering_layout_option, test_graphml_clustering_layout_attributes | `phuse_cluster` and coordinates only when requested | done |
| REQ-GRAPHCLUSTERING-2 | S-GRAPHCLUSTERING-1 | cluster fit uses all indexed embeddings regardless of filters | test_graphml_clustering_fit_ignores_kind_filter | fit set is independent of `--kind` and `--rel` | done |
| REQ-GRAPHCLUSTERING-3 | S-GRAPHCLUSTERING-1 | fit uses exactly one cosine distance per pair `i < j` | test_graphml_clustering_distances_are_unique_pairs | condensed pair distances without diagonal or duplicates | done |
| REQ-GRAPHCLUSTERING-4 | S-GRAPHCLUSTERING-1 | fit applies average linkage | test_graphml_clustering_average_linkage_cut | hierarchy from average linkage | done |
| REQ-GRAPHCLUSTERING-5 | S-GRAPHCLUSTERING-1 | hierarchy is cut into at most 6 clusters | test_graphml_clustering_average_linkage_cut, test_graphml_clustering_layout_attributes | cluster count per export | done |
| REQ-GRAPHCLUSTERING-6 | S-GRAPHCLUSTERING-1 | cluster ids are positive integers | test_graphml_clustering_layout_attributes | `phuse_cluster` values on chunk nodes | done |
| REQ-GRAPHCLUSTERING-7 | S-GRAPHCLUSTERING-1 | chunk nodes carry `phuse_cluster` with their cluster id | test_graphml_clustering_layout_attributes | chunk node attribute assignment | done |
| REQ-GRAPHCLUSTERING-8 | S-GRAPHCLUSTERING-1 | nodes without a cluster id carry `phuse_cluster` 0 | test_graphml_clustering_layout_attributes | file and external node sentinel | done |
| REQ-GRAPHCLUSTERING-9 | S-GRAPHCLUSTERING-1 | document declares `phuse_cluster` with GraphML type `int` | test_graphml_clustering_layout_attributes | key declaration in the exported document | done |
| REQ-GRAPHCLUSTERING-10 | S-GRAPHCLUSTERING-1 | every exported node carries `x` and `y` per the PCA layout rules | test_graphml_clustering_coordinates_match_pca | coordinates identical to `--layout pca` | done |
| REQ-GRAPHCLUSTERING-11 | S-GRAPHCLUSTERING-1 | degenerate fit input leaves every chunk node at `phuse_cluster` 0 | test_graphml_clustering_degenerate_input | zero/one embedding row | done |
| REQ-GRAPHCLUSTERING-12 | S-GRAPHCLUSTERING-1 | repeated exports produce identical `phuse_cluster` values | test_graphml_clustering_reproducible | reproducibility | done |
| REQ-GRAPHCLUSTERING-13 | S-GRAPHCLUSTERING-1 | clustering layout is not persisted | test_graphml_clustering_no_side_effects | SQLite remains unchanged | done |
| REQ-GRAPHCLUSTERING-14 | S-GRAPHCLUSTERING-1 | clustering layout does not change queries | test_graphml_clustering_no_side_effects | query results remain unchanged | done |

## 13. Graph similarity

| ID | Section | Rule | Test | Scenario | Status |
|---|---|---|---|---|---|
| REQ-GRAPHSIMILARITY-1 | S-GRAPHSIMILARITY-1 | similarity edges only with `--similar` | test_graphml_similarity_threshold | no `similar` edge without the option | done |
| REQ-GRAPHSIMILARITY-2 | S-GRAPHSIMILARITY-1 | similarity input is every embedding regardless of filters | test_graphml_similarity_input_ignores_kind_filter | `--kind code` mutual k=1 finds no pair because the neighbour of chunk 2 is a spec chunk | done |
| REQ-GRAPHSIMILARITY-3 | S-GRAPHSIMILARITY-1 | pair similarity is the cosine; no self pairs | test_graphml_similarity_threshold | weights equal the cosines 0.8 and 0.96; the exact edge set holds no self pair | done |
| REQ-GRAPHSIMILARITY-4 | S-GRAPHSIMILARITY-1 | threshold mode keeps pairs at or above `--sim-min` | test_graphml_similarity_threshold | 0.7 keeps two pairs, 0.5 adds the 0.6 pair | done |
| REQ-GRAPHSIMILARITY-5 | S-GRAPHSIMILARITY-1 | neighbour set: `--sim-k` most similar, lower chunk id wins ties | test_graphml_similarity_knn_tie_break | chunks 4 and 5 tie at 0 and pick chunk 1 | done |
| REQ-GRAPHSIMILARITY-6 | S-GRAPHSIMILARITY-1 | knn mode takes the union of neighbour sets | test_graphml_similarity_knn_tie_break | k=1 and k=2 edge sets | done |
| REQ-GRAPHSIMILARITY-7 | S-GRAPHSIMILARITY-1 | mutual mode needs both directions and `--sim-min` | test_graphml_similarity_mutual | k=1, k=2, k=2 with 0.7, defaults, and -1 | done |
| REQ-GRAPHSIMILARITY-8 | S-GRAPHSIMILARITY-1 | per-mode defaults 0.7; 5; 10 and 0.5 | test_graphml_similarity_threshold, test_graphml_similarity_knn_tie_break, test_graphml_similarity_mutual | exports without `--sim-k` or `--sim-min` | done |
| REQ-GRAPHSIMILARITY-9 | S-GRAPHSIMILARITY-1 | `--sim-k` below 1 or `--sim-min` outside -1 to 1 exits 2 | test_graphml_similarity_parameter_validation, tests/test_cli_contract.py::test_graph_similar_parameter_errors | rejected values, no output file; boundary values -1 and 1 accepted | done |
| REQ-GRAPHSIMILARITY-10 | S-GRAPHSIMILARITY-1 | unused `--sim-k`/`--sim-min` exits 2 | test_graphml_similarity_parameter_validation, tests/test_cli_contract.py::test_graph_similar_parameter_errors | parameter without `--similar` or with a mode that does not use it | done |
| REQ-GRAPHSIMILARITY-11 | S-GRAPHSIMILARITY-1 | hash-embedder store refuses `--similar` with exit 2 | test_graphml_similarity_refuses_hash_store, tests/test_cli_contract.py::test_graph_similar_refuses_hash_store | marker `hash` → error, no output file; plain export still works | done |
| REQ-GRAPHSIMILARITY-12 | S-GRAPHSIMILARITY-1 | one edge per pair, lower to higher chunk id, `rel` `similar` | test_graphml_similarity_threshold | edge keys `(1, 2)` and `(2, 3)` appear once each | done |
| REQ-GRAPHSIMILARITY-13 | S-GRAPHSIMILARITY-1 | both endpoints are exported chunk nodes | test_graphml_similarity_input_ignores_kind_filter | `--kind code` keeps `(1, 2)` and drops pairs with spec chunks | done |
| REQ-GRAPHSIMILARITY-14 | S-GRAPHSIMILARITY-1 | `--rel` without `similar` drops similarity edges | test_graphml_similarity_rel_filter | `--rel uses` and `--rel similar` | done |
| REQ-GRAPHSIMILARITY-15 | S-GRAPHSIMILARITY-1 | similarity edges carry `weight` = pair similarity | test_graphml_similarity_threshold | weights 0.8, 0.6, 0.96 | done |
| REQ-GRAPHSIMILARITY-16 | S-GRAPHSIMILARITY-1 | similarity edges leave `x`, `y`, `phuse_cluster` unchanged | test_graphml_similarity_keeps_layout | node data identical with and without `--similar` for pca and clustering | done |
| REQ-GRAPHSIMILARITY-17 | S-GRAPHSIMILARITY-1 | repeated exports give identical similarity edges | test_graphml_similarity_reproducible | byte-identical documents | done |
| REQ-GRAPHSIMILARITY-18 | S-GRAPHSIMILARITY-1 | similarity is not persisted | test_graphml_similarity_no_side_effects | SQLite dump unchanged, no `similar` row in `edges` | done |
| REQ-GRAPHSIMILARITY-19 | S-GRAPHSIMILARITY-1 | similarity does not change queries | test_graphml_similarity_no_side_effects | query results and corrections unchanged | done |
