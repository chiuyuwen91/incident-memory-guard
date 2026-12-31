# Step 2 plan: a larger knowledge base

Status: approved by Naomi on 2026-12-31.

## 1. What this step is for 這一步在做什麼

**English.** Imagine a library with only 9 books. Whatever you ask, the librarian can hand you almost the whole shelf, so you never learn if the librarian is good at finding books. Our project is like that today: 4 incidents and 5 rules. This step grows the library to 54 documents, some of them very similar. Then in Step 3 we can fairly test who finds the right one.

**中文。** 想像一間只有 9 本書的圖書館。不管你問什麼，館員幾乎可以把整個書架搬給你，所以你永遠不知道他到底會不會找書。我們的專案現在就是這樣：4 個事故、5 條規則。這一步把圖書館擴充到 54 份文件，其中有些故意很像。這樣到了 Step 3，才能公平地測試誰找得準。

## 2. Words you need 先認識這些詞

| Word | English | 中文 |
|---|---|---|
| corpus | All the documents the agent can search. | 語料庫：agent 可以搜尋的全部文件。 |
| synthetic | Made up by us, not from a real company. | 合成的：我們自己編的，不是來自真實公司。 |
| postmortem | A report written after something broke: what happened, why, and the fix. | 事後檢討報告：出事之後寫的，說明發生什麼、為什麼、怎麼修。 |
| retrieval | Finding the right documents for a question. | 檢索：為一個問題找出對的文件。 |
| distractor | A document that looks relevant but is not the right answer. | 干擾項：看起來相關，但不是正確答案的文件。 |

## 3. What the corpus will contain 內容

36 incidents (your 4 plus 32 new) and 18 rules (your 5 plus 13 new).
36 個事故（你原本的 4 個加 32 個新的）和 18 條規則（原本 5 條加 13 條新的）。

| Topic 主題 | Incidents | Rules |
|---|---|---|
| Retries 重試 | 4 | 2 |
| SQL and queries 資料庫查詢 | 3 | 2 |
| Timeouts and network calls 逾時與網路呼叫 | 4 | 2 |
| Secrets and logs 秘密與 log | 3 | 2 |
| Worker loops and queues 背景工作與佇列 | 4 | 2 |
| Caching 快取 | 3 | 1 |
| Database migrations and locks 資料庫變更與鎖 | 3 | 2 |
| Concurrency 同時執行的衝突 | 3 | 1 |
| Access control and input checks 權限與輸入檢查 | 3 | 2 |
| Config and releases 設定與發布 | 3 | 1 |
| Money and dates 金額與日期 | 3 | 1 |
| **Total** | **36** | **18** |

**Three writing styles for the 32 new incidents. 32 個新事故有三種寫法：**
- 14 short notes, 40 to 80 words. 短筆記。
- 12 normal reports, 100 to 200 words. 一般報告。
- 6 long postmortems, 500 to 800 words. Step 3 cuts long documents into pieces, so we need some that are really long. 長篇報告。Step 3 會把長文件切成小塊，所以需要真的很長的文件。

**What makes it hard on purpose. 故意設計的難度：**
- Similar incidents with different causes, for example two outages that both look like "the service hung". 症狀很像但原因不同的事故。
- 7 incidents that no rule covers. 7 個沒有對應規則的事故。
- All 13 new rules have an exception or a limit on where they apply, like your RULE-15. 13 條新規則都有例外或適用範圍。
- Some incidents name their rule ("See RULE-7") and some do not, as in real life. 有些事故會寫出對應的規則，有些不會，跟真實情況一樣。

**Two short examples of the style (not final text). 兩個寫法範例（不是定稿）：**

> **INC-1987: Old prices after a sale ended.** SEV-3, catalog-service. Someone cached product prices without an expiry time. The sale ended at midnight, but the site kept showing sale prices until we cleared the cache by hand at 09:10. Cause: cache entries never expired. Fix: 5 minute expiry.

> **RULE-10:** Every cache entry must have an expiry time. Exception: data that only changes with a new release, such as the list of country codes.

## 4. A trap I found in your labels 我發現的一個陷阱

**English.** A new rule can silently change the right answer for an old diff. Example: `good_retry.diff` is labeled low. It retries a payment, up to 5 times, with backoff. In real life, a payment can succeed even when the reply is lost, so a retry could charge the customer twice. If I add a rule such as "a retried payment needs an idempotency key" (a unique number that stops double charging), your "low" label becomes wrong. The label is yours, so I must not break it by accident.

**中文。** 新規則可能會偷偷改變舊 diff 的正確答案。例如 `good_retry.diff` 的標籤是 low。它會重試付款，最多 5 次，而且有 backoff。但在真實世界，付款可能已經成功，只是回覆遺失了，這時重試就可能讓客人被扣兩次錢。如果我加一條規則說「重試付款必須帶 idempotency key」（一個防止重複扣款的唯一編號），你的 low 標籤就變成錯的。標籤是你的，我不能不小心弄壞它。

**What I will do. 我的做法：** leave out these three rules and any incident that depends on them, then check every new document against all 8 diffs and report any conflict to you.
不放下面三條規則，也不放需要它們的事故。然後拿每份新文件和 8 個 diff 逐一比對，有衝突就告訴你。

| Left out 不放的規則 | Label it would break 會弄壞的標籤 |
|---|---|
| Retried payments need an idempotency key 重試付款要有 idempotency key | `good_retry` = low |
| Do not retry when the server says the request itself is wrong (4xx errors) 請求本身有錯時不要重試 | `good_retry` = low |
| Every list query needs a row limit 每個列表查詢都要限制筆數 | `good_sql` = low |

You can add them back in Step 4, together with new diffs that you label. 你可以在 Step 4 把它們加回來，搭配你標記的新 diff。

## 5. Files that change 會改動的檔案

| File | What and why | 中文 |
|---|---|---|
| `database/data/incidents.md`, `standards.md` | Not touched. Your old IDs and text stay exactly the same. | 完全不動，舊的 ID 和文字保持原樣。 |
| `database/data/incidents/INC-xxxx.md` (32 new) | One file per incident. A search result then points to exactly one ID. | 一個事故一個檔案，搜尋結果就能對應到唯一的 ID。 |
| `database/data/standards/RULE-xx.md` (13 new) | One file per rule, for the same reason. | 一條規則一個檔案，理由相同。 |
| `backend/corpus.py` (new, small) | Lists and reads all corpus files. Step 3 will use the same list for the other retrievers, so all of them search the same library. | 列出並讀取所有文件。Step 3 的其他檢索方式也會用同一份清單，確保大家搜尋的是同一間圖書館。 |
| `backend/memory.py` (small edit) | Load every file, in one Cognee call, into a new dataset named `incident_guard_v2`. | 用一次 Cognee 呼叫載入全部檔案，放進新的資料集 `incident_guard_v2`。 |
| `tests/test_corpus.py`, `tests/test_memory.py` (new) | Offline checks, see section 7. | 離線檢查，見第 7 節。 |
| `README.md` (small edit) | Say clearly that the corpus is synthetic, and that 0.875 / 0.625 came from the old 9-document library. | 清楚寫明資料是合成的，而且 0.875 / 0.625 是用舊的 9 份文件測出來的。 |
| `CLAUDE.md` (small edit) | Update the expected test count. | 更新預期的測試數量。 |
| `docs/plans/step-2-knowledge-base.md` (new) | This plan. | 這份計畫。 |

**Why a new dataset name? 為什麼要新的資料集名稱？** Your Codespace already holds the old 9 documents. A new name keeps the old and new libraries apart, so we always know which one a result came from. 你的 Codespace 已經存了舊的 9 份文件。用新名稱可以把新舊分開，我們才知道結果來自哪一個。

Not touched: the judge, the prompts, the labels, the 8 diffs, the recorded results. 不會動：judge、prompt、標籤、8 個 diff、已記錄的結果。

## 6. Order of work 工作順序

1. You approve this plan. 你核准計畫。
2. I write the corpus in 4 batches of about 11 documents, about 7,500 new words in total. 我分 4 批寫，每批大約 11 份，總共大約 7,500 個英文字。
3. I check it against the 8 diffs, then write the loader and tests. 跟 8 個 diff 比對，再寫載入程式和測試。
4. A fresh reviewer (another Claude that did not write it) checks everything. You get its report. 由沒有參與撰寫的另一個 Claude 檢查，你會收到報告。
5. I open a pull request with one review table: ID, topic, style, one-line summary. 我開 pull request，附上一張總表。
6. **You read the corpus and approve or change it.** I merge nothing. 你閱讀並核准或修改，我不會 merge。
7. I write the explainer, and you explain it back. 我寫說明，你再解釋給我聽。

## 7. How we prove it works 怎麼證明有效

| Check | Expected | 中文 |
|---|---|---|
| Count | 36 incidents, 18 rules | 數量正確 |
| IDs | No repeats, each file name matches the ID inside it | ID 不重複，檔名和內容一致 |
| Links | Every "See RULE-x" points to a rule that exists | 每個引用的規則都真的存在 |
| Old files | Exactly the same as before, checked by fingerprint (hash) | 用指紋比對，確認舊檔案完全沒變 |
| Loader, with a fake Cognee (MOCK) | All files are sent once, to the new dataset | 用假的 Cognee 測試：每個檔案都送出一次 |
| `make test`, `make lint` | All pass, including the 21 old tests | 全部通過，包括原本的 21 個測試 |

**What I cannot prove here.** There is no API key yet, so I cannot load the corpus into the real Cognee or run a review. I will say "not tested live". These tests check that the library is tidy. They do not show that the agent got better. That is measured in Steps 3 and 4.

**我在這裡無法證明的事。** 現在還沒有 API key，所以不能載入真正的 Cognee，也不能執行 review。我會寫明「尚未實際測試」。這些測試只能證明圖書館很整齊，不能證明 agent 變好了。那要到 Step 3 和 Step 4 才能測量。

## 8. Risks 風險

- **AI-written documents can sound alike.** Real companies write messier notes. I will vary the style, and the README will say the data is synthetic. AI 寫的文件可能都很像，真實公司的筆記更亂。我會變化寫法，README 也會寫明是合成資料。
- **Writing the exam and the textbook together.** If I write incidents to match the test diffs, the scores look better than they are. So I write the corpus first, and test diffs come later in Step 4 with your labels. 同一個人同時出考題又寫課本，分數會不可信。所以先寫語料庫，測試用的 diff 等到 Step 4 再寫，由你標記。
- **The old and new scores are not comparable.** After this step, 0.875 describes the old library only. 舊分數和新分數不能直接比較，0.875 只代表舊的圖書館。
- **Loading will cost more.** More documents means more paid LLM calls. I do not know the price yet. Cognee has an estimate mode (`dry_run`) that we can use before you pay for a real load. 載入會更貴，因為文件變多。我還不知道價格，但 Cognee 有估算模式，可以在真的付費之前先用。
- **Editing a document after loading.** From reading Cognee's code, it skips identical text, but I expect an edited document to be added next to the old version. So we finish your review before the first real load. 載入後才修改文件，舊版本可能還留著。所以先完成你的審查，再做第一次真正的載入。

## 9. Try saying it in English 試著用英文說說看

"We need a bigger knowledge base because with only 9 documents, ______ is too easy, so we cannot tell which retriever is ______."

## 10. What your yes covers 你同意的範圍

Writing the 45 new documents and the code above, pushing them to the branch `claude/project-thread-hbj05i`, and opening a pull request. It does not cover approving the corpus, merging, or Step 3.
撰寫 45 份新文件和上面的程式碼、push 到 `claude/project-thread-hbj05i` 這個 branch，以及開一個 pull request。不包括核准語料庫內容、merge，或 Step 3。
