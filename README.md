# clean-code

A small Python 3.15+ project demonstrating SOLID and Clean Code practices with
Pydantic v2 domain models and an explicit input-mapping boundary.

Manufacturers, products, and order lines are immutable Pydantic models. `Order` is
a mutable Pydantic aggregate whose collection and lifecycle are changed only through
its methods. Pydantic owns structural validation; the aggregate retains business
invariants and `Decimal` monetary calculations.

## Requirements

- Python 3.15 or newer
- pip

Pydantic is a runtime dependency. pytest, Ruff, and mypy are development dependencies.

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
│       ├── domain/
│       │   ├── __init__.py
│       │   ├── types.py
│       │   ├── manufacturer.py
│       │   ├── manufacturer_test.py
│       │   ├── product.py
│       │   ├── product_test.py
│       │   ├── order_line.py
│       │   ├── order_line_test.py
│       │   ├── order_status.py
│       │   ├── order.py
│       │   └── order_test.py
│       └── validation/
│           ├── __init__.py
│           ├── models.py
│           ├── models_test.py
│           ├── mapping.py
│           └── mapping_test.py
├── Makefile
├── pyproject.toml
└── README.md
```

Tests use the `*_test.py` naming convention and live next to the source modules
they exercise. Pytest discovers them under `src/clean_code`. The domain has no
infrastructure dependencies such as databases, web frameworks, or message brokers.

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

Alternatively, `make setup` creates `.venv` with `python3.15` and installs the
package with development tools. Run `make` to list all targets.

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
- An order line captures product and manufacturer identifiers/names, unit price, currency, and quantity.
- Every line in one order must use the same currency.
- Quantities must be positive integers; booleans are not accepted.
- Prices use finite, non-negative `Decimal` values. Binary floating-point values are rejected.
- Product currency values are normalized to uppercase three-letter codes; order-line snapshots require that canonical form. This format check does not verify membership in the ISO 4217 registry.
- An empty order has no currency and a total of `Decimal("0")`.

`Manufacturer`, `Product`, and `OrderLine` are frozen Pydantic models. `Order` is a
mutable Pydantic aggregate by design: its internal collection and lifecycle can change only
through its methods, while callers receive an immutable tuple snapshot of its lines.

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

## Pydantic model architecture

Pydantic v2 is used consistently for domain models and external input contracts.
The shared `clean_code.base.DomainModel` configures `frozen=True`,
`extra="forbid"`, `str_strip_whitespace=True`, and `validate_assignment=True`.
This gives immutable domain entities and value objects one validation policy:
unknown fields are rejected, surrounding whitespace is removed from strings, and
field values are validated at construction. Models are created with keyword
arguments, as usual in Pydantic, and support `model_validate()` and `model_dump()`.

`Entity` builds on `DomainModel` for entities identified by a stable ID.
`Manufacturer` and `Product` implement only `_identity()`; equality and hashing
are defined once in `Entity` and compare the entity type and its identifier.

`MutableDomainModel` inherits that configuration with `frozen=False` for models
whose fields are intentionally mutable. It is used by the input contracts; it does
not make the domain entities mutable. The aggregate's mutable state is separately
encapsulated in `Order` private attributes.

Shared annotated field types in `clean_code.domain.types` express non-empty strict
text, positive strict integer quantities, finite non-negative `Decimal` amounts,
and currency formats. Field declarations and Pydantic constraints handle structural
validation; model-specific validators handle normalization such as converting a
product currency to uppercase. Monetary values must not be supplied as binary
floating-point numbers.

### Creating domain models

Domain models are created with named fields; positional arguments are not
accepted. Pydantic also supports validation from mappings and serialization:

```python
from decimal import Decimal

from clean_code.domain import Manufacturer, Product

manufacturer = Manufacturer(manufacturer_id="acme", name="Acme Ltd.")
product = Product(
    product_id="widget-001",
    name="Widget",
    manufacturer=manufacturer,
    unit_price=Decimal("12.50"),
    currency="pln",
)

same_product = Product.model_validate(
    {**product.model_dump(), "manufacturer": manufacturer}
)
assert same_product.currency == "PLN"
```

`Product.manufacturer` accepts only a `Manufacturer` instance, so a dumped product
needs its manufacturer object restored before validation.

`Manufacturer`, `Product`, and `OrderLine` are frozen snapshots. Attempts to
assign to their fields raise Pydantic's `ValidationError`. Structural validation
raises `ValidationError` at model construction or mapping validation.

## Input validation and mapping boundary

The `clean_code.validation` package defines contracts for external request shapes:

- `ProductInput` validates product data and embeds the domain `Manufacturer`
  directly, avoiding a duplicate manufacturer model.
- `OrderLineInput` validates a product/manufacturer snapshot and quantity.
- `OrderInput` validates order creation data; omitted `lines` defaults to an empty
  list, allowing an empty draft.

These contracts reuse the shared domain field types where their semantics match.
They can accept external representations supported by their Pydantic field
definitions, such as decimal text for request amounts, while the domain's strict
monetary type requires a `Decimal`. Unknown fields are rejected.

Use `model_validate()` at an external-data boundary, then call the explicit mapper
when an application operation needs a domain object. Mapping is deliberately kept
for products, order lines, and orders because input contracts and domain objects
have different responsibilities. A separate `ManufacturerInput` is unnecessary:
`Manufacturer` itself is the validated model used in the nested product contract.

Pydantic owns structural validation and input normalization, not business decisions.
The domain independently enforces its invariants even when a caller bypasses the
validation package. In particular, order-wide currency consistency, conflicting
product snapshots, aggregate mutation rules, totals, and lifecycle transitions
remain the responsibility of domain objects.

### Validating and mapping input

```python
from decimal import Decimal

from clean_code.validation import ProductInput, product_to_domain

request = ProductInput.model_validate(
    {
        "product_id": "widget-001",
        "name": "Widget",
        "manufacturer": {
            "manufacturer_id": "acme",
            "name": "Acme Ltd.",
        },
        "unit_price": "12.50",
        "currency": "pln",
    }
)

product = product_to_domain(request)
assert product.unit_price == Decimal("12.50")
assert product.currency == "PLN"
```

Invalid input raises Pydantic's `ValidationError`. The mapper creates domain
objects through their normal constructors, so domain invariants are checked again.

### Explicit mapping API

The `clean_code.validation` package exports conversions in both directions:

- `product_to_domain` / `product_from_domain`
- `order_line_to_domain` / `order_line_from_domain`
- `order_to_domain` / `order_from_domain`

For orders, `order_to_domain` applies each line through `Order.add_product`.
Consequently the aggregate—not Pydantic or the mapper—rejects mixed currencies
and conflicting snapshots. `OrderInput` is a creation contract, not a persistence
representation of the complete lifecycle: mapping a domain order to input and back
creates a new draft and does not restore its status.

## Domain usage

```python
from decimal import Decimal

from clean_code.domain import Manufacturer, Order, Product

manufacturer = Manufacturer(manufacturer_id="acme", name="Acme Ltd.")
product = Product(
    product_id="widget-001",
    name="Widget",
    manufacturer=manufacturer,
    unit_price=Decimal("12.50"),
    currency="PLN",
)

order = Order(order_id="order-2026-001")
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

## Tests and quality checks

Run tests and quality checks from the repository root:

```bash
python -m pytest
ruff check src/clean_code
ruff format --check src/clean_code
mypy src/clean_code
```

The same checks are available through `make`:

```bash
make test       # pytest
make lint       # ruff check and ruff format --check
make typecheck  # strict mypy
make check      # everything the CI runs
make format     # apply Ruff fixes and formatting
```

Pytest discovers colocated `*_test.py` modules below `src/clean_code`.
Ruff linting, formatting validation, and strict mypy checking cover that same
source-and-test tree. The formatter check is non-mutating.

## Continuous integration

GitHub Actions runs on pushes to `main` and `feat/**`, pull requests targeting
`main`, and manual dispatch. The workflow uses Python 3.15 and performs:

1. Installation of the project and `.[dev]` dependencies.
2. Pytest over `src/clean_code`.
3. Ruff lint checks over `src/clean_code`.
4. Ruff formatting validation with `ruff format --check`.
5. Strict static type checking with mypy over `src/clean_code`.

## Development principles

- Keep domain rules inside the domain model, not in infrastructure adapters.
- Give each entity and value object one clear responsibility.
- Expose small, explicitly typed public interfaces.
- Encapsulate aggregate state and validate changes at its boundary.
- Prefer immutable value objects and snapshots where they protect invariants.
- Use `Decimal` for money and meaningful exceptions for invalid operations.
- Use Pydantic field constraints for structural validation in domain and input models; keep aggregate business rules in domain methods.
- Test normal, boundary, invalid, and mapping scenarios next to the relevant modules.
