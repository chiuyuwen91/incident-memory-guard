# Short commands for Incident Memory Guard. Run "make" to list them.
PYTHON ?= python3.12
PY ?= .venv/bin/python
DIFF ?= database/samples/bad_retry.diff

.DEFAULT_GOAL := help
.PHONY: help setup setup-dev lock test test-db lint load db db-stop load-vectors review eval eval-retrieval

help:
	@echo "make setup      install everything (about 1.4 GB)"
	@echo "make setup-dev  install only what the tests and lint need (cannot run reviews)"
	@echo "make test       run the offline tests (no network, no keys)"
	@echo "make test-db    test the real database and embedding model (needs make setup, make db)"
	@echo "make lint       check the code for simple errors"
	@echo "make load       load the sample data into Cognee (needs .env, run once)"
	@echo "make db         start Postgres with pgvector (needs Docker and .env)"
	@echo "make db-stop    stop Postgres, the stored data stays"
	@echo "make load-vectors    embed the knowledge base and store it in Postgres (no key)"
	@echo "make eval-retrieval  measure search only on the dev diffs (no key, needs make setup, make db)"
	@echo "make review     review one diff (needs .env), DIFF=path to choose it"
	@echo "make eval       rerun the eval (needs .env, paid calls, overwrites results)"
	@echo "make lock       rebuild requirements.txt from requirements.in (needs uv)"

setup:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r requirements.txt -r requirements-dev.txt

setup-dev:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -r requirements-dev.txt

lock:
	uv pip compile --python-version 3.12 requirements.in -o requirements.txt

test:
	$(PY) -m pytest -q tests

test-db:
	$(PY) -m pytest -q tests_db

lint:
	$(PY) -m ruff check .

load:
	$(PY) -m presentation.guard load

db:
	docker compose up -d --wait

db-stop:
	docker compose down

load-vectors:
	$(PY) -m backend.vector_store

eval-retrieval:
	$(PY) -m backend.eval_retrieval

# The guard exits 1 on high risk, so make also prints an error line. That is expected.
review:
	$(PY) -m presentation.guard review $(DIFF)

eval:
ifeq ($(CONFIRM),1)
	$(PY) -m backend.evaluate
else
	@echo "This makes about 40 or more paid LLM calls and overwrites"
	@echo "database/evals/results.json and results.md."
	@echo "To continue, run: make eval CONFIRM=1"
	@exit 1
endif
