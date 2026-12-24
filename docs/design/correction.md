---
slug: CORRECTION
---

# phuse — Design: Query Correction

Design decisions for the S-CORRECTION-1 aspect. Every decision
carries a stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are
never renumbered or reused. The decision index lives in
[Design-Index.md](Design-Index.md).

## D-PHUSE-16: Typo-tolerant query correction

Serves: `REQ-CORRECTION-1` to `REQ-CORRECTION-5`
Decision: Query correction ranks unknown tokens against the stored vocabulary in memory.
Risk: Preparing trigrams for every vocabulary word adds latency to queries that need no correction.
Constraint: Query correction MUST identify eligible unknown tokens before preparing vocabulary trigrams.
RejectedAlternatives: Soundex and Metaphone collide on compound identifiers; `spellfix1` requires a SQLite build option; a trigram table duplicates correction data.

The vocabulary is a SQLite table rebuilt from chunk symbols and chunk text at
the end of every index run: identifier tokens are lowercased, snake_case and
camelCase parts are split (`rendezvous_` also yields `rendezvous`). Rebuilding
re-reads stored chunks only — no embedding recomputation (REQ-CORRECTION-4).

Correction runs in the query path, in memory: a token with length at least 4
that is not in the vocabulary is corrected to the vocabulary word with the
smallest Damerau-Levenshtein distance, gated by at least 2 shared character
trigrams, with the length-adaptive distance limit 1/2/3 (REQ-CORRECTION-1,
REQ-CORRECTION-2). When a correction exists, the corrected query replaces the
original for ranking: the original's FTS prefixes (`is*`, `what*`; D-PHUSE-59) and its
vector ranking are noise-dominated by the misspelled token, and merging both
lists lets chunks that match common prefixes outvote the corrected hits —
measured on this repository, `what is rendevouzes doing` returned HostTrace
noise at rank 1 under weighted merging and LaneEngine hits under replacement.
Every result carries the `corrections` field, and the human output prints one
note line per correction (REQ-CORRECTION-3).

The length-adaptive limits are required in practice: `rendevouzes` → `rendezvous`
has distance 3 (length 11, limit 3), while the same limit at length 8 produced
a measured false positive, `concepts` → `accepts` (distance 3): a valid
natural word absent from the code vocabulary was corrected to an unrelated
identifier. Limits 1 (length 4–5), 2 (6–9), 3 (≥ 10) block that case and keep
the motivating one. Residual limitation: a valid natural word with a
distance-compliant vocabulary neighbor can still be corrected; `--no-correct`
is the escape hatch (REQ-CORRECTION-5). With Markdown indexing (D-PHUSE-17), the
vocabulary gains prose words: common English words that occur in `spec/` or
`docs/` become known tokens and are no longer correction candidates.
