# Anchor Migration Map

One-time mapping from the legacy `<KIND>-PHUSE-<NN>` grammar to grammar v2
(`S|REQ-<SLUG>-<NN>` with the spec file's frontmatter slug, `D-PHUSE-<NN>` with the
project identifier). Serial numbers are assigned once in document order (G6.3);
they are never a function of position afterwards.

This document is the legacy resolution: anchors quoted in git history and older
pull requests stay valid only through this table. The anchor check exempts this
file from G6.5 because it quotes legacy anchors by design.

## Section and requirement anchors

| Legacy | v2 | Spec file |
| --- | --- | --- |
| REQ-PHUSE-10 | REQ-CHUNKING-1 | chunking.md |
| REQ-PHUSE-11 | REQ-CHUNKING-2 | chunking.md |
| REQ-PHUSE-12 | REQ-CHUNKING-3 | chunking.md |
| REQ-PHUSE-13 | REQ-CHUNKING-4 | chunking.md |
| REQ-PHUSE-14 | REQ-CHUNKING-5 | chunking.md |
| REQ-PHUSE-15 | REQ-CHUNKING-6 | chunking.md |
| REQ-PHUSE-44 | REQ-CHUNKING-7 | chunking.md |
| REQ-PHUSE-46 | REQ-CHUNKING-8 | chunking.md |
| REQ-PHUSE-47 | REQ-CHUNKING-9 | chunking.md |
| REQ-PHUSE-48 | REQ-CHUNKING-10 | chunking.md |
| REQ-PHUSE-49 | REQ-CHUNKING-11 | chunking.md |
| REQ-PHUSE-50 | REQ-CHUNKING-12 | chunking.md |
| S-PHUSE-03 | S-CHUNKING-1 | chunking.md |
| REQ-PHUSE-30 | REQ-CORRECTION-1 | correction.md |
| REQ-PHUSE-31 | REQ-CORRECTION-2 | correction.md |
| REQ-PHUSE-32 | REQ-CORRECTION-3 | correction.md |
| REQ-PHUSE-33 | REQ-CORRECTION-4 | correction.md |
| REQ-PHUSE-34 | REQ-CORRECTION-5 | correction.md |
| S-PHUSE-10 | S-CORRECTION-1 | correction.md |
| REQ-PHUSE-25 | REQ-EMBEDDINGS-1 | embeddings.md |
| REQ-PHUSE-26 | REQ-EMBEDDINGS-2 | embeddings.md |
| REQ-PHUSE-27 | REQ-EMBEDDINGS-3 | embeddings.md |
| S-PHUSE-06 | S-EMBEDDINGS-1 | embeddings.md |
| REQ-PHUSE-40 | REQ-GRAPHEXPORT-1 | graph-export.md |
| REQ-PHUSE-41 | REQ-GRAPHEXPORT-2 | graph-export.md |
| REQ-PHUSE-42 | REQ-GRAPHEXPORT-3 | graph-export.md |
| S-PHUSE-08 | S-GRAPHEXPORT-1 | graph-export.md |
| REQ-PHUSE-05 | REQ-INDEXING-1 | indexing.md |
| REQ-PHUSE-06 | REQ-INDEXING-2 | indexing.md |
| REQ-PHUSE-07 | REQ-INDEXING-3 | indexing.md |
| REQ-PHUSE-08 | REQ-INDEXING-4 | indexing.md |
| REQ-PHUSE-09 | REQ-INDEXING-5 | indexing.md |
| REQ-PHUSE-45 | REQ-INDEXING-6 | indexing.md |
| S-PHUSE-02 | S-INDEXING-1 | indexing.md |
| REQ-PHUSE-35 | REQ-PROSE-1 | prose.md |
| REQ-PHUSE-36 | REQ-PROSE-2 | prose.md |
| REQ-PHUSE-37 | REQ-PROSE-3 | prose.md |
| S-PHUSE-09 | S-PROSE-1 | prose.md |
| REQ-PHUSE-20 | REQ-QUERY-1 | query.md |
| REQ-PHUSE-21 | REQ-QUERY-2 | query.md |
| REQ-PHUSE-22 | REQ-QUERY-3 | query.md |
| REQ-PHUSE-23 | REQ-QUERY-4 | query.md |
| REQ-PHUSE-24 | REQ-QUERY-5 | query.md |
| REQ-PHUSE-39 | REQ-QUERY-6 | query.md |
| S-PHUSE-05 | S-QUERY-1 | query.md |
| REQ-PHUSE-16 | REQ-RELATIONSHIPS-1 | relationships.md |
| REQ-PHUSE-17 | REQ-RELATIONSHIPS-2 | relationships.md |
| REQ-PHUSE-18 | REQ-RELATIONSHIPS-3 | relationships.md |
| REQ-PHUSE-19 | REQ-RELATIONSHIPS-4 | relationships.md |
| REQ-PHUSE-38 | REQ-RELATIONSHIPS-5 | relationships.md |
| REQ-PHUSE-43 | REQ-RELATIONSHIPS-6 | relationships.md |
| S-PHUSE-04 | S-RELATIONSHIPS-1 | relationships.md |
| REQ-PHUSE-28 | REQ-ROBUSTNESS-1 | robustness.md |
| REQ-PHUSE-29 | REQ-ROBUSTNESS-2 | robustness.md |
| S-PHUSE-07 | S-ROBUSTNESS-1 | robustness.md |
| REQ-PHUSE-01 | REQ-SCOPE-1 | scope.md |
| REQ-PHUSE-02 | REQ-SCOPE-2 | scope.md |
| REQ-PHUSE-03 | REQ-SCOPE-3 | scope.md |
| REQ-PHUSE-04 | REQ-SCOPE-4 | scope.md |
| S-PHUSE-01 | S-SCOPE-1 | scope.md |

## Decision anchors

Decisions keep their global project-identifier form `D-PHUSE-<NN>`. The migration
strips legacy zero padding only: `D-PHUSE-01` to `D-PHUSE-09` become
`D-PHUSE-1` to `D-PHUSE-9`; `D-PHUSE-10` to `D-PHUSE-26` are unchanged.
