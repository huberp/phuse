---
managed: convention
desc: "Index of Domain Terms"
see: "docs/spec-writing-guardrails.md#process"
---
# phuse — Glossary

The glossary lists each domain term once and links it to its defining requirement (WG5). The linked anchor owns the definition; the short gloss only helps a reader find it and restates no requirement (WG2, WG8). Spec and design text use these terms and no synonyms (WG3). Terms are in alphabetical order.

| Term | Gloss | Defined in |
| --- | --- | --- |
| Alias | an anchor stored as a lookup name of a prose chunk | REQ-PROSE-3 |
| Anchor | the stable identifier of a section, requirement, or decision | REQ-PROSE-3 |
| Anchor definition | the heading that owns an anchor rather than citing it | REQ-RELATIONSHIPS-7 |
| Chunk | one indexed unit of code or prose text | REQ-CHUNKING-1, REQ-PROSE-2 |
| Chunk kind | the category of a chunk, such as `function` or `section` | REQ-QUERY-6, REQ-CHUNKING-7 |
| Cluster | a group of chunks that the clustering layout assigns one id | REQ-GRAPHCLUSTERING-6 |
| Corrected query | the query after typo correction against the vocabulary | REQ-CORRECTION-3 |
| Decision row | a Design-Index table row that maps a decision to requirements | REQ-RELATIONSHIPS-9 |
| Degraded mode | search with the hash embedder instead of the model | REQ-EMBEDDINGS-3 |
| Doc comment | the comment that precedes a definition and joins its chunk | REQ-CHUNKING-2 |
| Edge | a relation between two symbols | REQ-RELATIONSHIPS-1 |
| Embedding text | the chunk text that the embedder receives | REQ-CHUNKING-3 |
| Expansion hit | a result that graph expansion adds, carrying `via` | REQ-RELATIONSHIPS-3 |
| File node | the graph node that stands for one file path | REQ-GRAPHEXPORT-13 |
| Fixture block | source lines whose citation comments produce no edge | REQ-RELATIONSHIPS-8 |
| Graph expansion | one hop over the edges from the top hits | REQ-RELATIONSHIPS-3 |
| Hybrid retrieval | the combination of the full-text and the vector ranking | REQ-QUERY-1 |
| Index | the per-repository store of chunks, vectors, and edges | REQ-INDEXING-5 |
| Line-window chunk | the fallback chunk for a file that fails to parse | REQ-CHUNKING-6 |
| Minimum similarity threshold | the `sim` bound for vector-only results | REQ-QUERY-9 |
| Model registry | the table that maps a model name to its files and dimension | REQ-MODELSELECTION-1 |
| Neighbour set | the chunks with the highest pair similarity to one chunk | REQ-GRAPHSIMILARITY-5 |
| Pair similarity | the cosine value between the embeddings of two chunks | REQ-GRAPHSIMILARITY-3 |
| Part chunk | one numbered piece of a large function | REQ-CHUNKING-4 |
| Preamble chunk | the chunk that merges the small declarations of a file | REQ-CHUNKING-5 |
| Score | the rank-relative fused value of a result | REQ-QUERY-7 |
| Similarity (`sim`) | the absolute cosine value between query and chunk | REQ-QUERY-7 |
| Similarity edge | an exported `similar` edge between two chunks | REQ-GRAPHSIMILARITY-12 |
| Symbol | the qualified name that identifies a chunk | REQ-CHUNKING-7, REQ-CHUNKING-8, REQ-PROSE-3 |
| Vocabulary | the identifier tokens that query correction compares against | REQ-CORRECTION-4 |
