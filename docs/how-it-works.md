# How phuse finds code — the user guide

This is the end-user explanation of the retrieval algorithm. It quotes the
design decisions that own the behavior; `scripts/check_drift.py` enforces
those citations and the link from the top-level README. Changing one of the
cited decisions requires reviewing this document in the same change.

## 1. What gets stored when you index

`phuse index --repo .` walks the repository and cuts every source file into
chunks at symbol boundaries — each class, function, and method becomes one
chunk with its symbol, signature, doc comment, and body (D-PHUSE-2). Markdown
under `spec/` and `docs/` is chunked by headings. Every chunk is embedded
into a 384-dimensional vector, L2-normalized, and stored in SQLite next to a
full-text index and the relationship edges between symbols (D-PHUSE-10).
Re-indexing is incremental: unchanged files are skipped by their SHA-256.

## 2. Two signals, one ranking

A query is answered by two independent signals:

- **Lexical (BM25):** the FTS5 index ranks chunks whose text literally
  contains the query terms, including prefix matches.
- **Semantic (cosine):** the query is embedded and compared to every chunk
  vector by cosine similarity.

The two rankings are fused with Reciprocal Rank Fusion (k=60), so a chunk
that both signals agree on beats a chunk only one signal likes (D-PHUSE-12).
A real session, queried against this repository:

```text
$ phuse q "store schema foreign keys" -k 3
tests/test_phuse.py:587: tests::test_phuse::test_store_declares_foreign_keys [function] score=1.0 sim=0.5712
tests/test_phuse.py:606: tests::test_phuse::test_legacy_store_without_foreign_keys_is_rebuilt [function] score=0.9612 sim=0.5029
src/phuse/store.py:90: src::phuse::store::Store::__init__ [method] score=0.9607 sim=0.461
```

## 3. What the two numbers mean

- `score` is **rank-relative**: it is the fused ranking normalized by the top
  hit, so the first hit always shows `score=1.0` and the number says nothing
  about absolute relevance on its own (D-PHUSE-32).
- `sim` is the **raw cosine** between the query embedding and the chunk
  embedding, in [-1, 1]. It is the absolute measure of semantic closeness.

Rule of thumb: `score` orders the list, `sim` tells you whether to trust it.

## 4. Noise control: the similarity threshold

Vector-only hits whose `sim` falls below a minimum are dropped; if nothing
remains, phuse reports no hits with exit code 1 (D-PHUSE-33):

```text
$ phuse q "weather forecast tomorrow" -k 5
(no output, exit code 1 — no lexically matching text, no semantically close chunk)
```

The default threshold is model-specific — `all-MiniLM-L6-v2` 0.30,
`bge-small-en-v1.5` 0.55, hash fallback 0.20 — because the models saturate
differently. `--min-sim <value>` overrides it per query; `--min-sim 0`
disables the filter.

Hits that the **lexical** branch matched are exempt from the threshold
(D-PHUSE-33): a symbol, anchor, or keyword hit is relevant through its words,
not its embedding. Prefix matches count — `phuse q "banana bread recipe"`
finds the single occurrence of "bread**th**" in this repository even though
`sim` is -0.02. That exemption is what keeps `phuse sym`-style lookups and
exact identifiers working.

## 5. Typos and symbols

Query terms that are close to an indexed vocabulary word are corrected before
retrieval; the correction is printed as a `note:` line and can be disabled
with `--no-correct` (D-PHUSE-16). Specification anchors (`S|REQ|D-<NAME>-<NN>`
forms) are chunk aliases: `phuse sym D-PHUSE-33` jumps straight to the text
that defines a decision.

## 6. Graph expansion

For every surviving hit, phuse pulls its direct symbol neighbors
(`inherits`, `calls`, `uses`, `contains`) into the result list at half the
hit's score, each marked with the traversed edge in `via` (D-PHUSE-13). The
anchor relations `implements` and `tests` (code to spec, D-PHUSE-45) and
`serves` (decision to requirement, D-PHUSE-58) lead to the heading that
defines the anchor:

```text
docs/test-matrix.md:1: Test matrix (phuse) [section] score=0.5  via Test matrix (phuse) --contains--> Test matrix (phuse) :: 4. Relationships
```

`--no-expand` turns this off; `--kind code|spec` restricts the result kinds
(D-PHUSE-19).

## 7. Choosing a model

`phuse setup` downloads the default model (`all-MiniLM-L6-v2`, ~23 MB);
`phuse setup --model bge-small-en-v1.5` (~35 MB) selects a noticeably better
retrieval model (D-PHUSE-29). Without any model, phuse degrades to a
deterministic hash embedder: it is not semantic (`sim` is meaningless), but
the lexical branch and symbols keep working. Vectors are bound to the
embedder that produced them — after switching models, run one
`phuse index --full`.

## Maintenance rule

The decisions cited above own the behavior this guide describes:
D-PHUSE-2 (chunking), D-PHUSE-10 (vectors), D-PHUSE-12 (fusion), D-PHUSE-13
(expansion), D-PHUSE-16 (correction), D-PHUSE-19 (kind filter), D-PHUSE-32
(`sim`), D-PHUSE-33 (threshold). A change to any of them is an algorithm
change and must update this document in the same PR.
