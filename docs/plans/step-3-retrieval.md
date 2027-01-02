# Step 3 plan: a retrieval layer we can compare

Status: approved by Naomi on 2027-01-02.

## 1. What this step is for 這一步在做什麼

**English.** Your agent is a judge, and the library now has 54 documents. Before the judge decides, a librarian must bring the right pages. Today there is one librarian, Cognee. In this step we hire three more, give all of them the same question, and see who brings the right pages. Then we decide how many pages the judge should read.

**中文。** 你的 agent 像一位法官，圖書館現在有 54 份文件。法官判決之前，要有館員把對的那幾頁拿來。現在只有一位館員：Cognee。這一步我們再請三位，問他們同一個問題，看誰拿得準。然後再決定法官一次該讀幾頁。

## 2. Words you need 先認識這些詞

| Word | English | 中文 |
|---|---|---|
| chunk | A small piece of a document. | 文件切成的小塊。 |
| overlap | The end of one chunk is repeated at the start of the next, so an idea is not cut in half. | 前一塊的結尾在下一塊開頭重複，避免一句話被切成兩半。 |
| embedding | A list of numbers that stands for the meaning of a text. Similar meanings get similar numbers. | 代表文字意思的一串數字。意思相近，數字也相近。 |
| vector search | Finds chunks with a similar **meaning**. | 找**意思**相近的小塊。 |
| BM25 | Finds chunks with the same **words**. Rare words count more. | 找**用字**相同的小塊，少見的字分數較高。 |
| hybrid search | Uses both and combines the two rankings. | 兩種都用，再把兩份排名合併。 |
| pgvector | An add-on that lets the Postgres database store and compare embeddings. | 讓 Postgres 資料庫能儲存和比較 embedding 的外掛。 |
| top k | The best k results, for example top 3. | 排名最前面的 k 個結果。 |

## 3. The four retrievers 四位館員

| Retriever | Good at 擅長 | Weak at 弱點 | Needs an API key? |
|---|---|---|---|
| Cognee (what we have) | Links between facts 事實之間的關聯 | Paid, slower to inspect 要付費，較難檢查 | **Yes 要** |
| Vector only | "wait forever" finds "hang" 換句話說也找得到 | Exact names 精確的名稱 | No 不用 |
| BM25 only | Exact words such as `timeout` 精確的字 | Different words, same idea 換了說法就找不到 | No 不用 |
| Hybrid | Both 兩者兼顧 | More parts to explain 要解釋的東西較多 | No 不用 |

The embedding model is the one already in your `.env.example` (`all-MiniLM-L6-v2`). It runs on the computer itself, so it is free. We do not change it.
embedding 模型就是你 `.env.example` 裡原本那一個，在自己的電腦上跑，免費，不更換。

**Something I found in Cognee's code 我在 Cognee 程式碼裡的發現。** Your current call is not a pure graph search. With `auto_route=False`, Cognee 1.6.13 uses a mode called `HYBRID_COMPLETION`: it mixes document passages with graph links, and then an LLM **writes an answer**. It does not return a ranked list with scores. So:
- I keep your call as it is, and we describe it as "Cognee recall (its own hybrid of passages and graph)", not "graph only".
- For Cognee we can measure "is the right ID in the answer?", but not "at which rank?". I will leave its score empty, not invent one.

你現在的呼叫不是純粹的圖搜尋。它混合了文件段落和圖的關聯，再由 LLM **寫出一段答案**，沒有附分數的排名。所以我保留原本的呼叫，但描述要準確；而且對 Cognee 只能測「答案裡有沒有對的 ID」，不能測「排第幾」。我會把它的分數留空，不會編一個。

## 4. Design choices and why 設計選擇與理由

| Choice | Why | 為什麼 |
|---|---|---|
| **Chunk: up to 150 words, 30 words overlap** | Rules and short notes stay whole. Only longer documents are cut, mainly the 6 long postmortems of about 700 words. | 規則和短筆記保持完整，只切較長的文件，主要是 6 篇約 700 字的長報告。 |
| **Every chunk starts with its ID and title** | A piece from the middle of INC-2084 still says it is INC-2084, so it can be cited. | 從中間切出來的小塊也知道自己是哪個事故，才能引用。 |
| **Exact vector search, no index** | An index is a shortcut for huge data. We expect about 100 chunks, so comparing all of them is fast and misses nothing. | 索引是給大量資料用的捷徑。我們大約只有 100 塊，全部比一次就好，不會漏。 |
| **BM25 written by us, about 40 lines** | You can explain every line. Postgres has text search, but its built-in ranking is not BM25, so calling it BM25 would be wrong. | 每一行你都能解釋。Postgres 內建的文字搜尋排名不是 BM25，叫它 BM25 就不正確。 |
| **Hybrid by RRF (reciprocal rank fusion), k = 60** | Vector and BM25 scores use different scales, like Celsius and kilograms. RRF ignores scores and adds up ranks. 60 is the commonly used value, and we do not tune it. | 兩種分數單位不同，像攝氏和公斤不能相加。RRF 只看名次。60 是常用值，我們不調整它。 |
| **Cognee stays the default** | We change the default only when the numbers say so. | 有數字支持才換預設。 |

**One risk, already checked 已經檢查過的風險。** An embedding model silently ignores text after its limit. I read this model's own settings file: its limit is 256 tokens. I cut your 45 separate files into 150-word chunks as a trial, and the longest was 218 tokens, before adding titles to later chunks. So 150 words fits. I will still add a test that no chunk goes over the limit.
embedding 模型會默默忽略超過上限的文字。我讀了這個模型的設定檔，上限是 256 tokens。我用你 45 個獨立檔案試切 150 字的小塊，最長的是 218 tokens（後面的小塊還沒加標題）。所以 150 字放得下。我還是會加一個測試，確認沒有小塊超過上限。

## 5. What the judge sees (`backend/context.py`) 法官看到什麼

After retrieval, this file prepares the judge's reading pack, in this order:
檢索之後，這個檔案負責整理法官的閱讀資料，順序如下：

1. **Drop** chunks with no real match, for example a BM25 score of 0. 丟掉沒有真正相符的小塊。
2. **Remove repeats**: at most 2 chunks from one document. 去除重複，同一份文件最多 2 塊。
3. **Stay in budget**: about 2,000 tokens, which fits roughly 8 chunks. More text costs more and can hide the important line. 控制預算，大約 2,000 tokens，約 8 塊。太多文字比較貴，也會淹沒重點。
4. **Label** each chunk with its ID, so the citation check still works. 每塊標上 ID，引用檢查才能運作。
5. **Optional compression**: for a long diff, keep the changed lines and 3 lines around them, and never cut silently. 可選的壓縮：長的 diff 只留改動的行和前後各 3 行，而且一定會註明有刪減。

Strategies to compare: top 3 vs top 8, with and without compression. Honest note: your 8 diffs are all under 1 KB, so compression will probably change nothing on them. We need longer diffs in Step 4 to test it properly.
要比較的策略：top 3 對 top 8，有壓縮對沒壓縮。老實說，你的 8 個 diff 都不到 1 KB，壓縮大概不會有差別，要到 Step 4 有較長的 diff 才能真正測試。

## 6. What can be proven without a key 沒有 key 能證明什麼

| Part | Without a key 沒有 key | With a key 有 key 之後 |
|---|---|---|
| Chunking, BM25, fusion, context rules | Yes, fully 可以完整測試 | |
| Vector and hybrid on the real documents | Yes, the model needs no key, only a one-time download 可以，只需下載一次模型 | |
| Hit rate for 3 retrievers | Yes, a first small measurement 可以做初步的小測量 | |
| Cognee in the comparison | No 不行 | Yes 可以 |
| Verdicts, missed-block rate, cost per review | No 不行 | Yes 可以 |

**The question must be the same for everyone.** Today an LLM first writes a one-sentence summary of the diff, and that needs a key. Without a key, I will use the changed lines of the diff as the search text. That is fair among the three free retrievers, but it is not the final setup, and the results will say so. When you have a key, all four get the same LLM summary, made fresh in each run.
**每位館員要拿到同一個問題。** 現在是由 LLM 先寫一句 diff 摘要，這需要 key。沒有 key 時，我用 diff 裡改動的行當搜尋文字。這對三個免費的方法是公平的，但不是最終設定，結果會註明。有 key 之後，四個都用同一句 LLM 摘要，每次執行重新產生。

**How small is the first measurement?** Only 5 of your 8 diffs name an expected ID, 9 IDs in total. That can show that something is broken. It cannot show which retriever is best. Step 4 does that.
**第一次測量有多小？** 8 個 diff 裡只有 5 個有寫預期的 ID，總共 9 個。這只能看出有沒有東西壞掉，不能決定誰最好，那是 Step 4 的事。

## 7. Your decision: the dev split 你的決定：dev split

"Dev" is the practice exam, which we may look at while building. "Test" is the final exam, which we may not. **I suggest your 8 existing diffs all become dev**, because we have already seen their answers. The new diffs you label in Step 4 can then give us a clean test set. I will not change any label.
Dev 是練習考，開發時可以看；test 是正式考，不能看。**我建議現有的 8 個 diff 全部當 dev**，因為我們已經看過答案了。Step 4 你標記的新 diff 再拿來做乾淨的 test。我不會改任何標籤。

## 8. Files that change 會改動的檔案

**Part A: the retrievers 檢索**

| File | What | 中文 |
|---|---|---|
| `backend/chunking.py` (new) | Cut documents into chunks with IDs | 切小塊並標上 ID |
| `backend/retrieval.py` (new) | One shared interface, `retrieve(query, k)`, and the hybrid fusion | 共同介面與排名合併 |
| `backend/bm25.py` (new) | Word search | 用字搜尋 |
| `backend/embeddings.py`, `backend/vector_store.py` (new) | Make embeddings, store and search them in Postgres | 產生 embedding，存進 Postgres 並搜尋 |
| `database/schema.sql`, `docker-compose.yml` (new) | The table, and Postgres with pgvector, reachable only from your own machine | 資料表，以及只有本機能連的 Postgres |
| `backend/eval_retrieval.py` (new) | Hit rate and recall at k, saved to a **new** results file | 計算命中率，存到**新的**結果檔 |

**Part B: what the judge sees 法官看到的內容**

| File | What | 中文 |
|---|---|---|
| `backend/context.py` (new) | The five steps in section 5 | 第 5 節的五個步驟 |
| `backend/judge.py` (small edit) | Move the Cognee questions into a Cognee retriever with the shared interface, ask the chosen retriever, then build the context | 把 Cognee 的問題移到共同介面的 Cognee 檢索器，呼叫選定的檢索方式，再組合內容 |
| `backend/evaluate.py` (small edit) | Choose a retriever and strategy, record tokens per review, write to a new file | 可選檢索方式和策略，記錄 token，寫到新檔案 |

Also: tests for each new file, `Makefile`, `requirements.in` and the generated `requirements.txt`, `requirements-dev.txt`, `.env.example` (placeholder names only), `README.md`, `CLAUDE.md` (test count and commands), and this plan in `docs/plans/`.
另外還有測試、Makefile、requirements、`.env.example`（只有假的範例值）、README、CLAUDE.md 和這份計畫。

**Not touched 不會動：** the 54 documents, the labels, the 8 diffs, the recorded results (`results.json`, `results.md`), the prompt, the citation check and the downgrade rule. 54 份文件、標籤、8 個 diff、已記錄的結果、prompt、引用檢查和降級規則。

## 9. Downloads 要下載的東西

| Name | Source | Size | Where |
|---|---|---|---|
| `all-MiniLM-L6-v2` (ONNX version) | huggingface.co, account Qdrant | about 90 MB | Your Codespace and my cloud machine |
| `pgvector/pgvector:1.0.0-pg18` | Docker Hub, the pgvector project | about 174 MB compressed | Your Codespace |
| pgvector 1.0.0 source code | github.com/pgvector/pgvector | not measured, expected small | My cloud machine only, because Docker is not running there |
| `psycopg` 3.3.11, connects Python to Postgres | pypi.org | about 4 MB | Both |

`fastembed`, the package that runs the model, is already in your `requirements.txt`. You allowed the two addresses it needs, huggingface.co and us.aws.cdn.hf.co, on 2026-12-31. The offline tests still use a fake embedding, clearly labeled MOCK.
`fastembed` 已經在你的 `requirements.txt` 裡。你已經允許需要的兩個網址：huggingface.co 和 us.aws.cdn.hf.co。離線測試仍然使用標明 MOCK 的假 embedding。

## 10. Order of work 工作順序

1. You approve this plan. 你核准計畫。
2. **Part A**, in small commits: chunking, BM25, embeddings and Postgres, hybrid, the small measurement. A fresh reviewer checks it. Pull request A, then the explainer, and you explain it back. 做 Part A，由沒參與的 reviewer 檢查，開 PR，寫說明，你解釋給我聽。
3. **Part B**, only after that: context and judge. Same ending. 之後才做 Part B，結尾步驟相同。
4. When you add a key: Cognee, verdicts and cost, together with the live load still owed from Step 1. 你加了 key 之後：測 Cognee、判決和成本，並補上 Step 1 欠的實際載入。

I split it in two because this is the biggest step so far, and two small explanations are easier than one big one. 分成兩部分，因為這是目前最大的一步，兩次小的解釋比一次大的容易。

## 11. How we prove it works 怎麼證明有效

| Check | Expected | 中文 |
|---|---|---|
| Chunks | All 54 IDs appear, no text is lost, none is over the model's limit | 54 個 ID 都在、文字沒遺失、沒有超過上限 |
| BM25 and RRF | Match small examples calculated by hand | 和手算的小例子一致 |
| All retrievers | Same input and output shape, results from fakes in offline tests | 輸入輸出格式相同，離線測試用假資料 |
| Postgres | A separate command, `make test-db`, against a real database | 用另一個指令測真的資料庫 |
| Context | Budget kept, repeats removed, IDs kept | 不超過預算、去除重複、保留 ID |
| `make test`, `make lint` | All pass, including the 29 old tests | 全部通過，包括原本 29 個 |

## 12. Risks 風險

- **Fooling ourselves with 5 diffs.** I report counts such as 4 of 5, not only percentages, and I do not pick a winner. 樣本太小容易誤判，所以我寫「5 個中 4 個」，也不選冠軍。
- **Counting a mention as a hit.** INC-2041 contains the words "See RULE-7". For the three new retrievers, a hit counts only when the chunk **belongs to** RULE-7. Cognee's answer mixes sources, so there a mention is all we can see. This makes Cognee look slightly better, and the results will say so. INC-2041 裡提到 RULE-7，不代表找到了 RULE-7。新的三種只算真正屬於它的小塊；Cognee 只能看有沒有提到，會稍微佔便宜，結果會註明。
- **One more service to run.** Postgres must be on for vector and hybrid. If it is off, the guard gives an error and blocks, and never passes silently. 多一個要開的服務。沒開時會報錯並擋下，不會默默放行。

## 13. Try it 試試看

**A small number exercise. 小算術：** RRF gives each result `1 / (60 + rank)` and adds them up.

| Chunk | Vector rank | BM25 rank | Total |
|---|---|---|---|
| A | 1 | 4 | 1/61 + 1/64 = 0.0320 |
| B | 2 | 2 | 1/62 + 1/62 = ? |

Which one wins, A or B? Why might that be a good thing? 誰贏？為什麼這可能是好事？

**Fill in the blanks. 填空：** "Vector search looks for similar ______, BM25 looks for the same ______, and hybrid search uses both."

## 14. What your yes covers 你同意的範圍

Writing Parts A and B as above, the downloads in section 9, using the 8 old diffs as dev, pushing to the branch `claude/project-thread-fc4mr4`, and opening the pull requests. It does not cover merging, paid runs, changing labels, or Step 4.
撰寫 Part A 和 B、第 9 節的下載、用 8 個舊 diff 當 dev、push 到 `claude/project-thread-fc4mr4`、開 pull request。不包括 merge、付費執行、改標籤或 Step 4。
