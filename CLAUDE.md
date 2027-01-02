# Incident Memory Guard

A code review agent. It recalls past incidents and coding standards from Cognee, asks an LLM to judge a diff as high, medium or low with citations, and blocks a git push on high. Portfolio project: Naomi must be able to explain every part.

Layers, kept separate: `presentation/` (CLI, push check), `backend/` (judge, memory, prompts, eval), `database/` (data, samples, labels, results).

## Commands

| Task | Command | Healthy output |
|---|---|---|
| Install | `make setup` (all) or `make setup-dev` (tests and lint only) | `Successfully installed ...` |
| Test | `make test` (offline, no keys) | `52 passed, 199 subtests passed` |
| Database and model test | `make setup`, `make db`, then `make test-db` | `6 passed` |
| Lint | `make lint` | `All checks passed!` |
| Review | `make load` once, then `make review DIFF=database/samples/bad_retry.diff` | `Risk: HIGH`, cites INC-2041 and RULE-7, exit 1 (seen with the original 9 documents) |
| Eval | `make eval CONFIRM=1` (paid, overwrites results, ask first) | `accuracy 0.875 / 0.625`, `failed runs 0 / 0` (run committed 2026-12-15 on the original 9 documents, with / without memory) |
| Search eval | `make db`, then `make eval-retrieval` (no key, overwrites `retrieval_dev.*`) | `vector`, recall top 8: `8/9` |

Review and eval need `.env`. If you cannot run them, say "not tested live".

## Verification

- Before reporting a task complete, run the tests and lint and paste the real output.
- If a test fails, fix the code, not the test. Never delete or skip a failing test.
- For a bug fix, write the failing test first, confirm it fails for the expected reason, commit it, then make it pass without editing the test.
- After changing anything that calls Cognee or the LLM, run one real load and review and show the output.
- When the same mistake happens twice, add a correction line here. Keep this file under one page.

## Rules

- Before each module, write a plan in `docs/plans/`. Naomi approves it before any code. No features outside the plan.
- Naomi owns the eval design and labels. Never fill in or change a label. Never edit anything Naomi has called frozen.
- No fake results. Label anything mocked MOCK. Every README number comes from a real run.
- Call Cognee recall at runtime for every review. No hard-coded or cached answers.
- Do not change the embedding model or dimensions. It breaks stored data.
- Fictional data only. No em dashes in text. Commit small.
- Ask before pushes, permission changes, or changes to git remotes, hooks or `.entire/`. Ask before destructive commands (`rm -rf`, `reset --hard`). Never force-push or rewrite history.

## Secrets (this repo and its Entire checkpoints are public)

- Never read, print or search `.env` or `cognee_data/`. Never print environment variables.
- Never put a key, token or login link in a prompt, command, file or log. If one appears, stop, tell Naomi and do not push.
- Where the Entire CLI is installed, show Naomi `entire checkpoint list` and `entire checkpoint explain <id> --full` before each push. In Codespaces it needs `ENTIRE_TOKEN_STORE=file`.
- Entire owns `.git/hooks/pre-push`. Never overwrite it.

## Definitions (Naomi's, do not reword)

- high = the diff adds or changes behavior that matches an incident's root cause (for example a retry loop with no limit or no backoff) or breaks a numbered rule, AND recall returned that incident or rule as a citation.
- medium = the diff touches an area covered by a rule or incident but the match is unclear, or the citation is weak.
- low (safe) = the diff follows the rule (for example retry has a limit and backoff) or touches unrelated code, and memory returns no matching incident.
