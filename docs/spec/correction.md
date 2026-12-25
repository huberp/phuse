---
aspect: CORRECTION
---

## S-CORRECTION-1: Query correction

### REQ-CORRECTION-1: Query correction
phuse MUST compare each query token against the index vocabulary,
case-insensitively. A token with length at least 4 that is not in the
vocabulary MUST be corrected to a vocabulary word. Tokens with length below 4
MUST NOT be corrected.

### REQ-CORRECTION-2: Correction candidates
A correction candidate MUST share at least 2 character trigrams with the query
token. The Damerau-Levenshtein distance of a candidate MUST NOT exceed the
limit for the token length: 1 for lengths 4 to 5, 2 for lengths 6 to 9, and 3
for lengths 10 and above. phuse MUST select the candidate with the smallest
distance. Ties are broken by the shortest word, then by lexicographic order.

### REQ-CORRECTION-3: Corrected search
When at least one token is corrected, phuse MUST rank only the corrected
query. The original query MUST NOT contribute results. Every result MUST carry
the applied corrections in a `corrections` field. The human-readable output
MUST print one note line per correction before the hits.

### REQ-CORRECTION-4: Vocabulary
The vocabulary MUST contain the lowercased identifier tokens of chunk symbols
and chunk text, including snake_case and camelCase parts. Rebuilding the
vocabulary MUST NOT recompute embeddings.

### REQ-CORRECTION-5: Correction opt-out
`--no-correct` MUST disable the query correction for one `phuse q` call.
Corrections MUST NOT be applied and MUST NOT appear in the output.
