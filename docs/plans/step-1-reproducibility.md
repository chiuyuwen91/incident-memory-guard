# Step 1 plan: make the project reproducible

Status: approved by Naomi on 2026-12-31.

## 1. What this step is for 這一步在做什麼

**English.** Imagine you give a friend a cake recipe that says "some flour, bake for a while". Their cake will not match yours. Today our project is like that recipe. It ran in your Codespace, but the repo does not say which packages and versions it needs. "Reproducible" means another person can download the project, follow the steps, and get the same setup. This step does not make the agent smarter. It writes the exact recipe.

**中文。** 想像你給朋友一份蛋糕食譜，上面只寫「一些麵粉，烤一陣子」。朋友做出來的蛋糕不會跟你的一樣。我們的專案現在就像這份食譜：它在你的 Codespace 跑得起來，但 repo 沒有寫清楚需要哪些套件、哪些版本。「可重現」(reproducible) 的意思是：別人下載專案、照著步驟做，就能得到一樣的環境。這一步不會讓 agent 變聰明，只是把食譜寫精確。

## 2. Words you need 先認識這些詞

| Word | English | 中文 |
|---|---|---|
| package | Code someone else wrote that we install and use, such as `cognee`. | 套件：別人寫好、我們安裝來用的程式，例如 `cognee`。 |
| pin | Write the exact version, `cognee==1.6.13`, not just `cognee`. | 鎖定版本：寫明確切版本，而不是只寫名字。 |
| virtual environment | A separate box of packages for one project. | 虛擬環境：一個專案專用的套件盒子，不會影響其他專案。 |
| environment variable | A setting kept outside the code, such as an API key. | 環境變數：放在程式碼外面的設定，例如 API key。 |
| Makefile | A list of short commands. `make test` runs the longer test command for you. | 短指令清單：打 `make test`，它幫你執行比較長的測試指令。 |
| lint | An automatic check for simple code mistakes, such as an unused import. It does not run the program. | 自動檢查程式碼的小錯誤，像是沒用到的 import。它不會執行程式。 |
| offline test | A test that needs no internet and no API key. | 離線測試：不需要網路，也不需要 API key 的測試。 |

## 3. What I already checked 我已經檢查的事

These were checks only, done on copies outside your repo.
這些都只是檢查，在 repo 以外的副本上做的。

- **Tests:** all 14 tests pass with the network switched off. 測試：關掉網路後，14 個測試全部通過。
- **Secrets:** I scanned all of the public git history, including the 9 public Entire checkpoints (the saved chat records), with a tool called gitleaks and a second pattern search. I found no API keys, tokens or passwords, and no `.env` file was ever committed. gitleaks printed 338 warnings. All 338 are the same harmless text, the name of an API feature with a date in it. 秘密：我用 gitleaks 和另一次關鍵字比對，掃描了全部公開的 git 歷史，包括 9 個公開的 Entire checkpoint（對話紀錄）。沒有找到 API key、token 或密碼，`.env` 也從來沒有被 commit。gitleaks 有 338 個警告，但全部是同一段無害的文字：一個帶日期的 API 功能名稱。
  - Limit: scanners look for known patterns, so this is strong evidence but not proof. 限制：掃描工具只能找已知的樣式，所以這是很強的證據，但不是百分之百的證明。
- **A problem for new users:** the push check only looks for Python in a folder named `agentic-ai-hackathon-2/`. That folder is never committed. On a fresh copy the check stops with an error and blocks every push. I ran it and saw this. 新使用者會遇到的問題：push 檢查只會在 `agentic-ai-hackathon-2/` 資料夾裡找 Python，但這個資料夾不在 repo 裡。所以在新下載的專案上，它會報錯並擋下每一次 push。我實際執行過，確認會這樣。

## 4. Files that change 會改動的檔案

| File | What and why | 中文 |
|---|---|---|
| `requirements.in` (new) | The short shopping list: the 2 packages our code uses directly, `cognee==1.6.13` and `openai==3.77.0`. | 簡短的購物清單：我們的程式直接用到的 2 個套件。 |
| `requirements.txt` (new) | The full receipt: exact versions of all 169 packages, including the ones those 2 bring along. A tool generates it. Nobody edits it by hand. | 完整的收據：全部 169 個套件的確切版本，包括那 2 個套件帶進來的。由工具產生，不用手改。 |
| `requirements-dev.txt` (new) | Only what tests and lint need: `openai`, `pytest`, `ruff`. It installs in seconds. The full list takes about 1.4 GB. | 只放測試和 lint 需要的套件，幾秒就裝好。完整清單大約要 1.4 GB。 |
| `.env.example` (new) | The names of the settings, with fake values such as `your-key-here`. It never holds a real key. | 只列出設定的名稱，值是假的，絕對不放真的 key。 |
| `Makefile` (new) | `make setup`, `setup-dev`, `test`, `lint`, `load`, `review`, `eval`. | 短指令清單。 |
| `ruff.toml` (new) | Turns on basic error checks only. The current code already passes, so no code needs to change for it. | 只開啟基本錯誤檢查。現在的程式碼已經通過，不需要改。 |
| `.gitignore` (edit) | Also ignore `.venv/`, test and lint caches, and any `.env.*` file except `.env.example`. | 多忽略虛擬環境、快取檔，以及 `.env.example` 以外的所有 `.env.*` 檔。 |
| `presentation/pre_push_check.sh` (small edit) | Look for Python in `.venv/` first, then in the old folder, so your Codespace keeps working. | 先找 `.venv/`，再找舊資料夾，所以你的 Codespace 還是能用。 |
| `README.md` (edit "How to run" only) | Install steps that work on a fresh copy. The full rewrite stays in Step 7. | 只改「How to run」。完整改寫留到 Step 7。 |
| `CLAUDE.md` (rewrite, under one page) | See section 5. | 見第 5 節。 |
| `docs/plans/step-1-reproducibility.md` (new) | This plan, kept in the repo. | 把這份計畫存進 repo。 |
| `presentation/guard.py` (small edit, added after approval) | The end-of-step review found that a missing package was reported as "high risk". It is now a guard error. The push is still blocked, but for the true reason. | 核准後新增：結尾檢查發現，缺少套件時會被誤報成「high risk」。現在會正確顯示為 guard error。push 仍會被擋下，但原因是對的。 |

Not touched: `backend/`, the tests, the labels, the sample diffs and the recorded results.
不會動：`backend/`、測試、標籤、範例 diff、已記錄的結果。

## 5. The new CLAUDE.md 新的 CLAUDE.md

**English.** CLAUDE.md is the rule sheet that a coding agent reads before it works. Yours still describes the hackathon: the old repo name, the old deadline, and commands that no longer work. It also has over 1,000 words, and your brief asks for under one page.

**中文。** CLAUDE.md 是 coding agent 開工前會讀的規則表。現在的版本還停在 hackathon：舊的 repo 名稱、舊的截止時間，還有已經不能用的指令。它也超過 1,000 個字，而你的 brief 要求不超過一頁。

- **Add 新增:** the Commands section (install, tests, lint, eval, each with an example of healthy output) and the other verification rules from your brief. The eval example will be your recorded results, labeled as the run committed on 2026-12-15, not as a new run.
- **Keep, in shorter form 保留但縮短:** no secrets, no fake results, live Cognee recall, high needs a citation, three layers, your definitions of high, medium and low (word for word), do not change the embedding model, ask before pushes or permission changes, and the Entire privacy rules.
- **Remove 移除:** the hackathon goal, deadline, scope, demo checks and status.

## 6. Order of work 工作順序

One small commit for each line. 每一行一個小 commit。

1. This plan, then `.gitignore` and `.env.example`.
2. The three requirements files.
3. `Makefile` and `ruff.toml`.
4. The push check fix. Your brief says a bug fix starts with a failing test, so I commit the test first, see it fail, then fix the script.
5. `README.md` and `CLAUDE.md`.
6. Final check on a fresh copy, then a pull request for you to read. I will not merge it.

## 7. How we prove it works 怎麼證明有效

| Check | Expected | 中文 |
|---|---|---|
| Fresh copy, `make setup-dev`, `make test` with the network off | 14 old tests pass, plus the new push check test | 新的副本、關掉網路：原本 14 個測試加上新測試都通過 |
| `make lint` | `All checks passed!` | lint 通過 |
| Fresh copy, `make setup` | All 169 packages install and `cognee` reports 1.6.13 | 169 個套件都裝好，`cognee` 顯示 1.6.13 |
| Ask git about `.env`, `.env.local`, `.env.example` | The first two are ignored, the last is not | 前兩個被忽略，最後一個不會 |
| Secret scan again | No new findings | 再掃一次，沒有新發現 |

**What I cannot prove here.** I have no API key, so I cannot run a real review or the eval. After the pull request is ready, you run `make load` and one `make review` in your Codespace. Until then I will say "not tested live".

**我在這裡無法證明的事。** 我沒有 API key，所以不能執行真的 review 或 eval。PR 準備好之後，請你在 Codespace 執行 `make load` 和一次 `make review`。在那之前，我會寫明「尚未實際測試」。

## 8. Risks 風險

- **Different versions.** I know your recorded 0.875 used `cognee` 1.6.13. I do not know which `openai` version it used. I tested the offline tests with 3.77.0. If your Codespace has another version, we pin yours instead. 版本不同：我知道你記錄的 0.875 用的是 `cognee` 1.6.13，但不知道 `openai` 是哪個版本。如果你的 Codespace 是別的版本，就改成鎖定你的。
- **`make eval` replaces your recorded results.** The current eval script overwrites `results.json` and `results.md`, and makes about 40 or more paid LLM calls. In Step 1 the command prints a warning and runs only if you add `CONFIRM=1`. Comparing with the last run comes in Step 4. `make eval` 會覆蓋你記錄的結果，而且大約要呼叫付費 LLM 40 次以上。所以 Step 1 先加上警告，要加 `CONFIRM=1` 才會執行。跟上次結果比較的功能留到 Step 4。
- **`.env.example` may miss a name.** I must not read your `.env`, so I use Cognee's own setting names. Please compare only the names, and do not paste any values. `.env.example` 可能漏掉某個名稱：我不能讀你的 `.env`，所以用 Cognee 官方的設定名稱。請你只比對名稱，不要貼出任何值。
- **Python version.** I plan for Python 3.12, where I checked the install. Python 版本：計畫用 3.12，我在這個版本上確認過可以安裝。

## 9. What your yes covers 你同意的範圍

The changes above, pushing them to the branch `claude/project-thread-cpah6u`, and opening a pull request. It does not cover merging or Step 2.
以上的改動、把它們 push 到 `claude/project-thread-cpah6u` 這個 branch，以及開一個 pull request。不包括 merge，也不包括 Step 2。
