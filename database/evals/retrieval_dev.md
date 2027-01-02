# Retrieval on the dev split

Query: the changed lines of each diff, not the LLM summary used in reviews.
Top 3 and top 8 count chunks, not documents. Two chunks can come from one document.
Cognee is not measured here, because it needs an API key.
This is a small check that search works. It is too small to pick a winner.

| retriever | hit rate top 3 | recall top 3 | hit rate top 8 | recall top 8 |
|---|---|---|---|---|
| bm25 | 4/5 | 5/9 | 4/5 | 7/9 |
| vector | 5/5 | 7/9 | 5/5 | 8/9 |
| hybrid | 4/5 | 6/9 | 4/5 | 7/9 |

Rank of each expected document (- means not in the top 8):

| diff | expected | bm25 | vector | hybrid |
|---|---|---|---|---|
| bad_retry.diff | INC-2041 | 1 | 1 | 1 |
| bad_retry.diff | RULE-7 | - | 5 | - |
| bad_sql.diff | INC-2077 | 1 | 1 | 1 |
| bad_sql.diff | RULE-3 | 7 | 3 | 5 |
| bad_timeout.diff | INC-2102 | 1 | 3 | 1 |
| bad_timeout.diff | RULE-9 | 7 | 1 | 3 |
| bad_secret_log.diff | INC-2130 | 1 | 1 | 1 |
| bad_secret_log.diff | RULE-12 | 2 | - | 3 |
| tricky_retry_no_backoff.diff | RULE-7 | - | 1 | - |
