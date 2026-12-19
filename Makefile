PYTHON ?= python3.15
VENV   ?= .venv
PORT   ?= 8000
PY     := $(VENV)/bin/python
SRC    := src/clean_code

.PHONY: help setup run test lint format typecheck check clean

help: ## Show available targets
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2}'

setup: $(PY) ## Create .venv and install the package with dev dependencies
$(PY): pyproject.toml
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install --quiet --upgrade pip
	$(PY) -m pip install --quiet -e '.[dev]'
	@touch $(PY)

run: setup ## Start the API with auto-reload (PORT, default 8000)
	$(VENV)/bin/uvicorn clean_code.api:create_app --factory --reload --port $(PORT)

test: setup ## Run the colocated unit tests
	$(PY) -m pytest -q $(SRC)

lint: setup ## Check style and common bugs
	$(VENV)/bin/ruff check $(SRC)
	$(VENV)/bin/ruff format --check $(SRC)

format: setup ## Fix style
	$(VENV)/bin/ruff format $(SRC)
	$(VENV)/bin/ruff check --fix $(SRC)

typecheck: setup ## Check types with strict mypy
	$(VENV)/bin/mypy $(SRC)

check: test lint typecheck ## Run everything the CI runs

clean: ## Remove the venv and caches
	rm -rf $(VENV) .pytest_cache .ruff_cache .mypy_cache build dist src/*.egg-info
