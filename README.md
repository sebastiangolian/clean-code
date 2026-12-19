# clean-code

A small Python 3.15+ project demonstrating SOLID and Clean Code practices through
an explicit, framework-independent order domain.

The domain models manufacturers, products, and orders. It uses typed interfaces,
immutable entities and value objects where appropriate, explicit validation, and
`Decimal` for monetary calculations. There are no runtime dependencies.

## Requirements

- Python 3.15 or newer
- pip

## Project layout

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml
├── docs/
│   └── domain-design.md
├── src/
│   └── clean_code/
│       ├── __init__.py
│       ├── greetings.py
│       └── domain/
│           ├── __init__.py
│           ├── manufacturer.py
│           ├── product.py
│           ├── order_line.py
│           ├── order_status.py
│           └── order.py
├── tests/
│   ├── test_greetings.py
│   ├── test_manufacturer.py
│   ├── test_product.py
│   ├── test_order_line.py
│   └── test_order.py
├── pyproject.toml
└── README.md
```

The `src/` layout ensures tests and local tooling exercise the installed package.
The domain package has no dependency on databases, web frameworks, message brokers,
or other infrastructure.

## Set up

Create and activate a virtual environment:

```bash
python3.15 -m venv .venv
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the package and development tools:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## Domain architecture

The public API is available from `clean_code.domain`:

| Type | Responsibility |
| --- | --- |
| `Manufacturer` | Immutable manufacturer entity; its stable ID defines identity. |
| `Product` | Immutable product entity associated with one manufacturer; validates product identity, price, and currency. |
| `OrderLine` | Immutable value object holding a commercial snapshot of a product and its manufacturer at the time it is added. |
| `Order` | Aggregate root; owns order lines, enforces invariants, calculates totals, and controls lifecycle transitions. |
| `OrderStatus` | Enumerates the supported order lifecycle states. |
| `InvalidOrderStateError` | Signals an operation that is not allowed in the current order state. |

### Relationships and invariants

- One `Manufacturer` can be associated with many `Product` objects.
- Each `Product` refers to exactly one `Manufacturer`.
- An `Order` contains zero or more `OrderLine` snapshots; it does not retain a mutable product catalogue.
- An order line captures product and manufacturer identifiers/names, unit price, currency, and quantity. Later catalogue changes therefore do not rewrite an existing order.
- Every line in one order must use the same currency.
- Quantities must be positive integers; booleans are not accepted as quantities.
- Prices use finite, non-negative `Decimal` values. Binary floating-point values are rejected.
- Currency values are normalized to uppercase three-letter codes. This format check does not verify membership in the ISO 4217 registry.
- An empty order has no currency and a total of `Decimal("0")`.

`Manufacturer`, `Product`, and `OrderLine` are frozen dataclasses. `Order` is a mutable aggregate by design: its internal collection and lifecycle can change only through its methods, while callers receive an immutable tuple snapshot of its lines.

### Order lifecycle

```text
DRAFT ── submit() ──> SUBMITTED ── approve() ──> APPROVED
  │                       │
  └──── cancel() ─────────┴──── cancel() ─────> CANCELLED
```

Only draft orders can be edited or submitted. Empty orders cannot be submitted.
Submitted orders can be approved or cancelled, but cannot be edited. Approved and
cancelled orders are terminal states. Invalid lifecycle operations raise
`InvalidOrderStateError`.

## Usage

```python
from decimal import Decimal

from clean_code.domain import Manufacturer, Order, Product

manufacturer = Manufacturer("acme", "Acme Ltd.")
product = Product(
    product_id="widget-001",
    name="Widget",
    manufacturer=manufacturer,
    unit_price=Decimal("12.50"),
    currency="PLN",
)

order = Order("order-2026-001")
order.add_product(product, quantity=2)

assert order.total == Decimal("25.00")
assert order.currency == "PLN"

order.submit()
order.approve()
```

Adding the same product again in draft state increases its existing line quantity,
provided its product and commercial snapshot is unchanged. A conflicting snapshot
for an existing product ID is rejected. Removing a missing product returns
`False`; removing an existing line returns `True`.

## Existing greeting example

The original application API remains available:

```python
from clean_code import create_greeting

print(create_greeting("Ada"))
# Hello, Ada!
```

An empty or whitespace-only name raises `ValueError`.

## Run tests

Run the complete test suite, including domain validation, boundary conditions,
invalid operations, lifecycle transitions, and interactions between domain objects:

```bash
python -m pytest
```

## Run quality checks

The project configures Ruff and strict mypy in `pyproject.toml`. Run the same
checks used by CI:

```bash
ruff check .
ruff format .
git diff --exit-code -- .
mypy
```

The formatting check intentionally runs `ruff format .` and then verifies that
formatting introduced no tracked changes with `git diff --exit-code -- .`.
If the diff check fails, review and commit the formatter's changes before
rerunning the checks. This mirrors the CI workflow exactly.

## Continuous integration

GitHub Actions runs on pushes to `main` and `feat/**`, pull requests targeting
`main`, and manual dispatch. The workflow uses Python 3.15 and performs:

1. Installation of the project and `.[dev]` dependencies.
2. Unit tests with pytest.
3. Ruff lint checks.
4. Ruff formatting validation.
5. Strict static type checking with mypy.

## Development principles

- Keep domain rules inside the domain model, not in infrastructure adapters.
- Give each entity and value object one clear responsibility.
- Expose small, explicitly typed public interfaces.
- Encapsulate aggregate state and validate changes at its boundary.
- Prefer immutable value objects and snapshots where they protect invariants.
- Use `Decimal` for money and meaningful exceptions for invalid operations.
- Test normal, boundary, and invalid scenarios.


### Explicit mapping

Application services use the mapping functions exported by `clean_code.validation`: `manufacturer_to_domain`, `product_to_domain`, `order_line_to_domain`, and `order_to_domain`. Matching `*_from_domain` functions create validated input representations. The mapping layer delegates invariants to domain constructors and `Order.add_product` instead of duplicating business rules. `OrderInput` represents creation data, not lifecycle state: converting an order back to input preserves its ID and lines, and mapping it again creates a new draft.
