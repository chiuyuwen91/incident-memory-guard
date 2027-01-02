# Incident Memory Guard

Incident Memory Guard is a code review agent that remembers past production incidents and team coding standards. It stores them as graph memory in Cognee, recalls the relevant facts for each diff, and asks an LLM to judge the diff as high, medium or low risk, with citations (incident and rule IDs) taken from that memory. A git pre-push check runs the review on the outgoing changes and blocks the push when the risk is high. Built for Track 4: AI Code Review and Governance, Agentic AI Hackathon 2.0.

## The problem

Teams repeat incidents because past postmortems and coding standards are not in front of the reviewer at push time. Generic AI reviewers have no memory of your incidents.

## How it works

1. A diff arrives at the pre-push check.
2. Cognee recall returns the related past incidents and coding standards.
3. The LLM judges the diff as high, medium or low risk, with INC and RULE citations.
4. Code checks every citation against the recalled memory, and a high verdict blocks the push.

## Why memory matters

These results were recorded on 2026-12-15 with the original 9-document knowledge base (4 incidents, 5 rules). They have not been measured again with the larger one described in [Knowledge base](#knowledge-base), so they say nothing about it yet.

We labeled 8 sample diffs (4 bad, 2 good, 2 tricky) and ran each one twice: once with Cognee memory, once without. Full numbers are in `database/evals/results.md` and `database/evals/results.json`.

| diff | expected | with memory | without memory | citations (with memory) |
|---|---|---|---|---|
| bad_retry | high | high | low | INC-2041, RULE-7 |
| bad_sql | high | high | high | INC-2077, RULE-3 |
| bad_timeout | high | high | low | INC-2102, RULE-9 |
| bad_secret_log | high | high | high | INC-2130, RULE-12 |
| good_retry | low | low | low | INC-2041, RULE-7 |
| good_sql | low | low | low | RULE-3, INC-2077 |
| tricky_retry_no_backoff | medium | high | low | INC-2041, RULE-7 |
| tricky_worker_loop | low | low | low | RULE-15 |

| metric | with memory | without memory |
|---|---|---|
| accuracy | 0.875 (7/8) | 0.625 (5/8) |
| false positive rate | 0.0 (0/3) | 0.0 (0/3) |
| citation correctness | 1.0 (5 rows) | not applicable |

Without memory the judge missed three diffs: `bad_retry` and `bad_timeout` (said low, expected high) and `tricky_retry_no_backoff` (said low, expected medium). On the first two its reason was that no matching incident or standard was found in the context. With memory, recall returned INC-2041 and RULE-7 for the retry diff and INC-2102 and RULE-9 for the timeout diff, and the judge flagged both as high.

## Knowledge base

All documents are synthetic. They describe a fictional company, were drafted by an AI and are not copied from real postmortems.

- 36 incidents: the 4 original ones, 14 short notes, 12 normal reports and 6 long postmortems (about 700 words each).
- 18 rules: the 5 original ones and 13 new ones, each with an exception or a limit on where it applies.
- Some incidents look alike but have different causes, and 7 incidents are not covered by any rule. This is on purpose, so that finding the right document is a real test.

`incidents.md` and `standards.md` hold the original 9 documents and are unchanged. Every new document has its own file in `database/data/incidents/` or `database/data/standards/`.

The larger knowledge base is not tested live yet: it has not been loaded into Cognee, and no review has used it.

## Search methods (retrieval)

Reviews still use Cognee. Next to it there are now three more search methods, so they can be compared later. They share one interface, `retrieve(query, k)`, and search the same documents.

| method | finds | needs |
|---|---|---|
| vector | chunks with a similar meaning | Postgres with pgvector, a local embedding model (no key) |
| bm25 | chunks with the same words | nothing |
| hybrid | both, combined by reciprocal rank fusion | the same as vector |

Documents are cut into chunks of up to 150 words with 30 words of overlap. The 54 documents give 95 chunks.

A first small check, without an LLM or an API key:

| retriever | hit rate top 3 | recall top 3 | hit rate top 8 | recall top 8 |
|---|---|---|---|---|
| bm25 | 4/5 | 5/9 | 4/5 | 7/9 |
| vector | 5/5 | 7/9 | 5/5 | 8/9 |
| hybrid | 4/5 | 6/9 | 4/5 | 7/9 |

Top 3 and top 8 count chunks, not documents. Hit rate counts the diffs where at least one expected document was found. Recall counts the expected documents found. How to read this:

- It uses only the 5 dev diffs that name an expected document, 9 documents in total. That is too few to pick a winner.
- The query is the changed lines of the diff. A real review sends a one-sentence LLM summary, which needs a key. Results can change with that query.
- Cognee is not in the table, because it needs a key.

Reproduce it with `make db` and `make eval-retrieval`. Ranks per diff are in `database/evals/retrieval_dev.md`.

## Demo

The expected results below were seen with the original 9-document knowledge base. They are not tested live with the larger one.

After the setup in [How to run](#how-to-run):

```
python -m presentation.guard review database/samples/bad_retry.diff
```

Expected: risk HIGH, cites INC-2041 and RULE-7, exit code 1.

```
python -m presentation.guard review database/samples/good_retry.diff
```

Expected: risk LOW, exit code 0.

```
python -m backend.evaluate
```

Expected: runs the 8 labeled diffs with and without memory and writes the results to `database/evals/`. The recorded run is the one in [Why memory matters](#why-memory-matters). This command overwrites those files, and a new run would use the larger knowledge base.

## A design decision: ask recall for facts only

The recall questions ask for facts only (which incidents involved this topic, which rules apply to it), and they are sent with `auto_route=False`. There are two reasons:

- With the default auto routing, fact questions returned 0 entries or a junk answer such as "Got it."
- Recall answers can carry a judgment about the diff (for example "This change resolves INC-2041"). To limit this, the topic of each question is a one-sentence neutral summary of the diff, never the raw diff, and the verdict is left to the judge.

## Architecture

Three layers, kept separate.

- `presentation/`
  - `guard.py`: the CLI (`load`, `review <diff_file>`, `review --staged`). Exit codes: 0 pass, 1 high risk, 2 bad usage, 3 guard error. Diffs longer than 20000 characters are truncated before the LLM call, with a notice.
  - `pre_push_check.sh`: the pre-push check. It reviews the outgoing changes, blocks on high risk, and fails closed on errors.
- `backend/`
  - `corpus.py`: lists and reads the knowledge base files.
  - `chunking.py`: cuts the documents into labeled chunks.
  - `retrieval.py`: the shared search interface, vector search and hybrid search.
  - `bm25.py`: word search.
  - `embeddings.py`: the local embedding model.
  - `vector_store.py`: stores and searches embeddings in Postgres.
  - `memory.py`: the Cognee client.
  - `judge.py`: recalls memory, calls the LLM, and enforces the hard rules in code.
  - `prompts.py`: the system prompt and the user prompt builder.
  - `evaluate.py`: runs the labeled diffs with and without memory and writes the results.
  - `eval_retrieval.py`: measures search only, without an LLM.
- `database/`
  - `data/`: the incidents and coding standards (synthetic, see [Knowledge base](#knowledge-base)).
  - `schema.sql`: the Postgres table for the chunks.
  - `samples/`: the sample diffs.
  - `evals/`: `results.json`, `results.md`, `error_analysis.md`, `retrieval_dev.json` and `retrieval_dev.md`.
  - `draft_labels.csv`: the eval labels.

How Cognee is used at runtime, on every review:

1. `cognee.remember` stores all knowledge base files in the dataset `incident_guard_v2` (one call, run once by `load`).
2. The judge asks the LLM for a one-sentence neutral summary of the diff.
3. The judge calls `cognee.recall` twice, with `datasets=["incident_guard_v2"]` and `auto_route=False`. The questions ask for facts only (which incidents involved this topic, which rules apply to it). They never contain the raw diff or any judgment words.
4. The LLM judges the diff using only the recalled text. Nothing is cached or hard-coded.

The LLM is reached through an OpenAI-compatible gateway, with the endpoint and key read from environment variables. Keys live in `.env`, which is never committed.

## Safety and honesty

Rules enforced in code, not only in the prompt:

- A citation is kept only if its ID (INC-number or RULE-number) appears in the recalled memory.
- A verdict of high needs at least one valid citation. Otherwise it is downgraded to medium, with a note in the reason.
- The pre-push check fails closed: if the guard errors, the push is blocked.
- Emergency override: set `GUARD_SKIP=1` to skip the check. It prints `GUARD SKIPPED (GUARD_SKIP=1)` and lets the push continue.
- All data is fictional sample data. No real company or personal data.
- On 2026-12-15 a real `git push` ran through Entire's hook and then the guard, the guard returned LOW and the push went through.
- `evaluate.py` has no automated tests. For `guard.py`, one test covers a missing package. For `pre_push_check.sh`, tests cover only how it finds Python and how it passes on the verdict.

Limits of the evaluation:

- Only 8 labeled diffs, and each mode was run once, so there is no measure of variance.
- The false positive rate is 0/3 in both modes, so it does not separate them.
- Citation correctness is inflated, because the code filter already removes citations that are not in memory.
- Citations on low-risk diffs are rules the diff complies with.
- One miss with memory: `tricky_retry_no_backoff`. The label is medium and the judge said high. The diff does break RULE-7, so the label is arguable. The label was not changed after seeing the results.
- Large diffs: the 20000-character cap means the part after the cut is not reviewed. A notice is printed when this happens.

Details are in [database/evals/error_analysis.md](database/evals/error_analysis.md).

## Security scan (Snyk Code)

Snyk Code scanned commit 6490c02 on branch main on 2026-12-15. Result: 0 High, 0 Medium, 2 Low. 7 files were analyzed (28% of the repo).

- Finding 1: Path Traversal (CWE-23) in `backend/judge.py`, where `main()` opens a diff file path taken from a command line argument.
- Finding 2: Path Traversal (CWE-23) in `presentation/guard.py`, where the `review` command opens a diff file path taken from a command line argument.

Both findings are not fixed. The file path comes from the local user on the command line, so the risk is low. Changing path handling could also break the pre-push check, so we documented it instead of rushing a change. A possible fix is to resolve the path and check that it is inside the repo or a temp folder.

## How to run

You need Linux or macOS, Python 3.12 and `make`. The commands below were checked on Linux only.

1. Get the code and install the packages. `make setup` installs about 1.4 GB. To run only the tests and lint, use `make setup-dev` instead. That smaller setup cannot run reviews, so the push check blocks every push with a guard error until you run `make setup`.

```
git clone https://github.com/chiuyuwen91/incident-memory-guard.git
cd incident-memory-guard
make setup
make test        # offline, needs no keys
make lint
```

2. Add your settings. Copy the example file, then put your own gateway address, API key and absolute storage paths in `.env`. Git ignores `.env`.

```
cp .env.example .env
```

3. Run it. These commands call the LLM, so they need the settings from step 2.

```
. .venv/bin/activate
make load                                           # load data/ into Cognee, run once (paid calls)
make review DIFF=database/samples/bad_retry.diff    # review one diff
python -m presentation.guard review --staged        # review staged changes
make eval CONFIRM=1                                 # paid calls, overwrites database/evals/
python -m backend.memory recall "What caused INC-2041 and which rule prevents it?"
```

If you loaded the data before the knowledge base grew, run `make load` again. The dataset has a new name, and reviews do not use the old one.

To try the new search methods, set `POSTGRES_PASSWORD` and `DATABASE_URL` in `.env`. They need Docker and `make setup`, but no API key. `make db` is not tested yet: the search was checked with Postgres 16 and pgvector 1.0.0 installed directly, not with the Docker image. The first run downloads the embedding model (about 90 MB) from huggingface.co.

```
make db                # start Postgres with pgvector
make test-db           # test the database code
make eval-retrieval    # load the chunks and measure the search
```

On a high verdict the guard exits with code 1, so `make review` also prints a `make: *** Error 1` line. That is expected.

Package versions are pinned. `requirements.in` lists what the code imports, and `requirements.txt` is generated from it with `make lock`.

Install the pre-push check. With Entire enabled, git's `pre-push` hook belongs to Entire, and it chains to `.git/hooks/pre-push.pre-entire`. Add the guard to the end of that file and keep the existing lines in it (for example the Git LFS check). Do not replace the file with `pre_push_check.sh`, because the script finds the repo root from its own location. Add these lines at the end:

```
_lfs_status=$?
if [ "$_lfs_status" -ne 0 ]; then exit "$_lfs_status"; fi
sh "$(dirname "$0")/../../presentation/pre_push_check.sh"
exit $?
```

The first two lines assume the previous command in the file is the Git LFS call. If your file has no earlier command, leave them out. The check runs after Entire's own hook. You can test it without pushing: `sh presentation/pre_push_check.sh --diff-file database/samples/bad_retry.diff` exits 1, and the same with `good_retry.diff` exits 0.

## Built with Entire

The project was built in Claude Code sessions with Entire enabled. Entire records a checkpoint with each commit, and the checkpoints are pushed to origin.

Decision checkpoint: 01M9Y1J89CTSZ8Y3RJ42DECJ2F
