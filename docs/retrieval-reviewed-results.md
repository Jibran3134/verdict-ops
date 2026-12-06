# Student-reviewed retrieval benchmark

The user confirmed the completed `artifacts/Retrieval-Queries-Review.xlsx`.
Twenty distinct student-written queries and relevance decisions were imported;
no individual review identities or dates were invented. The workbook is preserved.
`artifacts/retrieval-review-acceptance.json` records workbook and export hashes.
Original AI queries and their baseline are retained as separate `.ai-draft-v1.json` files.

| Evaluated backend | Queries | Recall@5 | MRR |
| --- | ---: | ---: | ---: |
| Local lexical, packaged 1,545-card snapshot | 20 | 0.85 | 0.550833 |
| Live KB, semantic model configured | 20 | 0.85 | 0.791667 |

Both runs use the new reviewed queries. Earlier AI-query measurements are a
different benchmark. The live result is a direct evaluation inside the deployed
KB container using its actual database/model configuration; no hosted model API
was called. Semantic configuration alone does not imply every retrieved result
originated from a semantic match: retrieval remains hybrid.

The local lexical CI floor rises from 0.75 to its measured 0.85. This small,
developer-oriented query set does not establish broad-domain retrieval quality.
Scorer training data and model weights were unchanged.

Validation: importer Ruff check; 10 retrieval/security tests; local evaluation
with `--gate`; live KB measurement. Windows sandbox blocked pytest temporary
directories on the first attempt; the same tests passed with normal filesystem
access and an explicit temporary directory.
