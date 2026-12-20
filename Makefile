PYTHON ?= python3.15
VENV   ?= .venv
PORT   ?= 8000
PY     := $(VENV)/bin/python
SRC    := src

.PHONY: help setup run test e2e lint arch format typecheck check clean

help: ## Show available targets
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

setup: $(PY) ## Create .venv and install the package with dev dependencies
$(PY): pyproject.toml
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install --quiet --upgrade pip
	$(PY) -m pip install --quiet -e '.[dev]'
	@touch $(PY)

run: setup ## Start the API with auto-reload (PORT, default 8000)
	$(VENV)/bin/uvicorn api:create_app --factory --reload --port $(PORT)

test: setup ## Run the colocated unit tests
	$(PY) -m pytest -q --ignore=$(SRC)/e2e $(SRC)

e2e: setup ## Run the end-to-end order scenario through the HTTP API
	$(PY) -m pytest -v $(SRC)/e2e

lint: setup ## Check style and common bugs
	$(VENV)/bin/ruff check $(SRC)
	$(VENV)/bin/ruff format --check $(SRC)

arch: setup ## Check import rules between layers and bounded contexts
	$(VENV)/bin/lint-imports

format: setup ## Fix style
	$(VENV)/bin/ruff format $(SRC)
	$(VENV)/bin/ruff check --fix $(SRC)

typecheck: setup ## Check types with strict mypy
	$(VENV)/bin/mypy $(SRC)

check: test e2e lint arch typecheck ## Run everything the CI runs

clean: ## Remove the venv and caches
	rm -rf $(VENV) .pytest_cache .ruff_cache .mypy_cache build dist src/*.egg-info
