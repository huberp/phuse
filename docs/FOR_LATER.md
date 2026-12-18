# For Later

Sole purpose of this document: parking ideas that are deliberately deferred.
Nothing here is committed to a release, and entries impose no requirement.
An entry moves out by becoming spec requirements (REQ-<SLUG>-<NN>) in its own
spec → design → implementation step; it is then removed from this list.

## Parked

### Code↔Spec cross-link (parked 2025-12-13, decided in the spec/docs indexing interview)

Code comments cite spec sections (`REQ-<SLUG>-3`, `D-<NAME>-14`, `sec. 20`); the prose index
(D-PHUSE-17) already carries the anchor forms as chunk aliases. Parked idea:
extract the citations from code chunks and store `specified-by` edges from the
code chunk to the spec chunk, so queries like "which code implements REQ-<SLUG>-3"
resolve over the graph. Expansion machinery, the `edges` table, and the alias
lookup already exist; the new work is citation extraction (regex over code
chunks) plus anchor normalization between the `REQ-<NAME>-<NN>` and `sec. n` spellings.

Deferred because the first markdown step was already scope-worthy on its own;
the cross-link adds ~30 % to spec/impl/tests for a feature that only pays off
once prose chunks exist and have proven useful in practice. Prerequisite
(shipped): markdown indexing, REQ-PROSE-1..3.

## Parked: edge symbols for function-part chunks

Large functions are chunked as `function-part` chunks with symbols like
`phu::arpeggiator::registerDefaultCommands#1/5`, but the edges extracted from
their bodies carry the base symbol (`...registerDefaultCommands`), which no
chunk carries as its own symbol. Every part-split function therefore
permanently resolves as external in the graph export (observed: 182 externals
on this repo even with correct per-file edge replacement). A clean fix
attributes edges per part or makes symbol resolution part-aware, and also
affects query neighbor expansion — its own Spec -> Design -> Impl step.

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

### Parked: nomic-embed-text-v1.5 in the model registry (spike 2026-12-18)

Spike on this repository (471 chunks, identical full index and 5-query set
with one negative control, quantized ONNX 138 MB, bge-small as baseline,
nomic task prefixes `search_query:`/`search_document:` applied on both
sides): disk 138.0 vs 34.7 MB (4x), full index 63.6 vs 23.0 s
(135 vs 49 ms/chunk, 2.8x, at batch size 8), query latency ~2x (33-35 vs
9-21 ms). Retrieval quality on the tested queries was equivalent: 6 vs 7
of 15 expected hits under a strict top-5 rubric, with identical semantic
hits on the threshold query at higher sims (0.83 vs 0.78); the negative
control behaves the same on both and would need a ~0.55 min_sim floor.
Three integration findings beyond the bge-base blockers (768-dim
HashEmbedder gap, own min_sim measurement, D-PHUSE-33): nomic's 2048-token
context is moot under D-PHUSE-2 chunking (chunks are short; 512 truncation
worked); the registry (D-PHUSE-29) has only a query prefix, but nomic
requires a document prefix too — a registry extension with its own spec
step; and batch size 32 at 512 context OOM-killed a 6 GB sandbox (SIGKILL
in the ONNX runtime), so batch size 8 is required — a memory-envelope fact
the embedder currently does not track per model. What keeps it parked: no
measurable quality gain on this corpus at 4x disk, 2.8x index, 2x query
cost, and no eval set to test code-heavy queries. Revisit with the eval
harness (see the Porter entry above); the batch-memory fact also matters
for any larger registry candidate, including bge-base (see the entry above).
