# clean-code

A minimal Python 3.15 application skeleton demonstrating a small, typed public API,
focused unit tests, and automated code-quality checks.

## Requirements

- Python 3.15 or newer
- pip (included with standard Python installations)

## Project layout

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml
├── src/
│   └── clean_code/
│       ├── __init__.py
│       └── greetings.py
├── tests/
│   └── test_greetings.py
├── .gitignore
├── .python-version
├── pyproject.toml
└── README.md
```

The package uses the `src/` layout so tests and local tooling exercise the installed
package rather than relying on the repository root being importable.

## Set up

Create and activate a virtual environment:

```bash
python3.15 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell, activate it with:

```powershell
.venv\Scripts\Activate.ps1
```

Install the package and development tools:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Use the application

The example API validates a name, trims surrounding whitespace, and returns a greeting:

```python
from clean_code import create_greeting

print(create_greeting("Ada"))
# Hello, Ada!
```

An empty or whitespace-only name raises `ValueError`.

## Run tests

```bash
python -m pytest
```

## Run quality checks

```bash
ruff check .
ruff format --check .
mypy
```

Ruff checks lint rules and formatting; mypy runs with strict type checking.

## Continuous integration

GitHub Actions runs on pushes and pull requests targeting `main`. The workflow sets up
Python 3.15, installs the project with its development dependencies, and runs pytest,
Ruff linting, Ruff formatting validation, and mypy.

## Development principles

- Keep public interfaces small and explicitly typed.
- Give functions one clear responsibility.
- Validate input at the boundary and raise meaningful exceptions.
- Cover normal, boundary, and invalid input with focused unit tests.
