# For Later

Sole purpose of this document: parking ideas that are deliberately deferred.
Nothing here is committed to a release, and entries impose no requirement.
An entry moves out by becoming spec requirements (REQ-<ASPECT>-<NN>) in its own
spec → design → implementation step; it is then removed from this list.

## Parked: edge symbols for function-part chunks

Large functions are chunked as `function-part` chunks with symbols like
`phu::arpeggiator::registerDefaultCommands#1/5`, but the edges extracted from
their bodies carry the base symbol (`...registerDefaultCommands`), which no
chunk carries as its own symbol. Every part-split function therefore
permanently resolves as external in the graph export (observed: 182 externals
on this repo even with correct per-file edge replacement). A clean fix
attributes edges per part or makes symbol resolution part-aware, and also
affects query neighbor expansion — its own Spec -> Design -> Impl step.

## Parked: scope-aware edge target resolution

D-PHUSE-13 resolves an edge target by its simple name against known classes
and keeps the raw text when two classes share the name (REQ-RELATIONSHIPS-2).
Many of those raw edges are resolvable with more information: the namespace of
the source symbol (`audio::Mixer` using `Lane` means `audio::Lane`), an exact
qualified match winning over a simple-name match, `using` declarations, and
partially qualified names (`audio::Lane` against `x::audio::Lane`). Fully
qualified names already resolve exactly (D-PHUSE-13). Related and still open: `Store.neighbors`
matches edges by simple name, which can link `A::put` to edges meant for
`B::put`, and part-split functions carry their edges on the base symbol.
Each is its own Spec -> Design -> Impl step.

## Parked: Porter stemming for the BM25 branch

Analysis (2026): stop words were rejected outright — BM25 IDF already
downweights frequent words, and MiniLM needs natural text in `embed_text`.
Stemming has a real but small benefit: FTS5 prefix matching
(`'"term"*'` in `Store.search_fts`) covers query-shorter-than-index
(`serial*` -> `serialization`); Porter would only add the remaining
directions (`processing` -> `process`, `lanes` -> `lane`). In prose both
inflections usually co-occur in the same chunk, and the cosine branch of
the RRF fusion already absorbs morphological gaps, so the expected effect
is 0-3 ranking changes and near-zero recall flips on this corpus.

The fix itself is cheap: `tokenize='porter unicode61'` on `chunks_fts`
plus a DROP/recreate migration (another `phuse index --full`), keeping
`embed_text` and the typo-correction vocabulary unstemmed. What keeps it
parked: there is no eval set to prove the benefit, and `bm25()` scores
shift everywhere, so the documented verification examples would need
rechecking. The higher-value prerequisite is a small eval harness
(20-40 query -> expected-hit pairs, Recall@10 over both branches), which
would also pay off for future changes to k, RRF weights, embedder, or
typo-correction parameters. Revisit stemming only on top of that harness.
Porter is English-only; German prose would actively regress under it.

## Parked: lexical gaps in the BM25 branch

Analysis (2026), against the query construction of D-PHUSE-59. Phrase,
boolean, `NEAR` and column-filter syntax for the user stay out: queries are
natural language or identifiers, exact strings belong to grep, the vector
ranking covers word order, and raw FTS5 syntax reintroduces the risk that
D-PHUSE-59 removes. Three smaller changes target measured gaps instead:

- camelCase parts: `unicode61` splits `PHU_MAX` at the underscore but keeps
  `LaneEngine` as one token, so `"engine"*` misses `LaneEngine` (probed on
  SQLite 3.50.4). Indexing the camelCase parts, which the correction
  vocabulary already splits (D-PHUSE-16), as an extra `chunks_fts` column
  closes the gap; this is a store schema change plus `phuse index --full`.
- Column weights: `bm25(chunks_fts, ...)` with a higher weight on `symbol`
  than on `text` ranks a name match above a body mention.
- Short prefixes: no `*` on tokens shorter than 3 characters; D-PHUSE-16
  records the noise from prefixes such as `is*`.

All three shift `bm25()` scores, so they wait for the eval harness named in
the Porter stemming entry; camelCase parts come first.

## Parked: learned reranking after RRF

A cross-encoder reranker could score query + chunk pairs after the FTS/vector
RRF fusion, mainly for ambiguous natural-language code queries. It would be a
second-stage precision improvement, not a replacement for FTS, vectors, or RRF,
and would not require reindexing. Exact symbol and anchor lookups should remain
on the FTS path. Candidate generation recall is the prerequisite: a reranker
cannot recover relevant chunks that never enter the candidate set.

Costs are query-time costs, not index-storage costs. A local ONNX reranker has
a one-time model download and CPU inference latency; a cloud reranker is
usually priced per 1,000 documents. Parked until a small labeled query set can
measure Recall@k, MRR, and latency for a local optional reranker over roughly
20-50 fused candidates. This entry creates no requirement.

## Parked: requiring `implements:` citations

`implements:` comments and the coverage report shipped with D-PHUSE-44; the
report only warns. Still parked: turn the report into a CI gate once the
requirement and decision gaps it lists are closed or exempted (decisions have
no exemption yet), and two gaps no code can close: REQ-AGENTTOOL-6 (client
documentation) and D-PHUSE-42 (ruff configuration and CI step) have no
definition to bind, so the gate needs an exemption mechanism first. Also
parked: attach preceding `#` comments to Python chunks (today only
docstrings attach; REQ-CHUNKING-9) so the explanatory comments are indexed
(citation lines stay out of the embedding, D-PHUSE-45). Each is its own
Spec -> Design -> Impl step.

## Parked: C++ test names in the test matrix

D-PHUSE-43 binds `tests:` comments above GoogleTest macros (`Suite.Case`), but
the test-matrix Test column and `check_drift.py` still extract Python
identifiers (`test_names`), so the two-way matrix check covers Python tests
only. Trigger: the first C++ test suite in a project using this tooling. Work:
accept `Suite.Case` names in the matrix, resolve them against the
`test_definition` bindings, and add a C++ fixture to the drift tests. Tracked
in huberp/phuse#50.
