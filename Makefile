# Short commands for Incident Memory Guard. Run "make" to list them.
PYTHON ?= python3.12
PY ?= .venv/bin/python
DIFF ?= database/samples/bad_retry.diff

.DEFAULT_GOAL := help
.PHONY: help setup setup-dev lock test lint load review eval

help:
	@echo "make setup      install everything (about 1.4 GB)"
	@echo "make setup-dev  install only what the tests and lint need (cannot run reviews)"
	@echo "make test       run the offline tests (no network, no keys)"
	@echo "make lint       check the code for simple errors"
	@echo "make load       load the sample data into Cognee (needs .env, run once)"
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
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check .

load:
	$(PY) -m presentation.guard load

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
