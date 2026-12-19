# Domain module design

## Scope and dependency direction

The `clean_code.domain` package models manufacturers, products, order lines, and
orders using Pydantic v2. Pydantic validates field types and structural constraints
in both domain and input models. Domain methods remain responsible for business
invariants and state transitions.

The `clean_code.validation` package defines application-facing request contracts
with explicit conversions to and from the domain. It is not a second implementation of domain validation:
shared annotated field types are reused where their semantics match, and mapping
remains only where input and domain responsibilities differ.

Outer layers depend on inner ones, never the reverse:

```text
api ────────────> application ──> domain
 └──> validation ───────────────> domain
infrastructure ──> application (implements its repository protocols)
```

`clean_code.application` declares repository `Protocol`s and implements use cases
by loading aggregates, calling domain methods, and saving the result.
`clean_code.infrastructure` provides in-memory implementations of those protocols.
`clean_code.api` exposes the use cases over HTTP; it maps application and domain
errors to status codes and contains no business rules.

## Shared Pydantic model configuration

`clean_code.base.DomainModel` is the common base for immutable domain entities and
value objects. Its configuration is:

- `frozen=True`: fields cannot be reassigned after construction;
- `extra="forbid"`: undeclared input fields are rejected;
- `str_strip_whitespace=True`: surrounding whitespace is removed from string fields;
- `validate_assignment=True`: assignments on mutable subclasses are validated.

Models are constructed with keyword arguments only, using the `__init__` that
Pydantic generates, and support Pydantic APIs such as `model_validate()` and
`model_dump()`. `MutableDomainModel` overrides only
`frozen=False`; it is used for intentionally mutable input contracts. The domain
aggregate does not expose mutable state through public model fields.

`Entity` is a mixin for entities whose identity is a stable identifier. It does
not choose mutability, so it is combined with either base:
`class Product(Entity, DomainModel)` or `class Order(Entity, MutableDomainModel)`.
Subclasses implement the abstract `_identity()` method; `Entity` uses it for
`__eq__` and `__hash__`, so two instances of the same entity type with the same
identifier are equal even when their other fields or internal state differ.
`Entity` must precede the Pydantic base in the class bases so that its equality
wins over Pydantic's field-by-field comparison; the reverse order raises
`TypeError` at class definition.

Shared aliases in `clean_code.domain.types` define reusable constraints:
non-empty strict strings, normalized non-empty identifiers, positive strict
integers, finite non-negative `Decimal` amounts, and canonical currency snapshots.
The field aliases centralize type-level constraints, while model-specific validators
implement normalization such as uppercasing product currencies. Strict quantity
validation rejects booleans as well as non-integer values.

## Domain model and responsibilities

- **Manufacturer** is an entity identified by a stable manufacturer ID. It owns
  manufacturer identity and validated descriptive data (including its non-empty name).
  It does not own products or orders.
- **Product** is an entity identified by a stable product ID and associated with exactly
  one manufacturer. It owns the product name and validated unit price/currency data.
  Product data is treated as a snapshot when it is added to an order, so later catalog
  changes cannot silently rewrite an existing order.
- **Order** is the aggregate root and owns its order lines and lifecycle. Callers change
  an order only through its public methods; the collection of lines is not exposed as
  a mutable collection.
- **OrderLine** is a value object owned by an order. It records the product identity,
  manufacturer identity, descriptive snapshot, quantity, and unit-price snapshot needed
  to calculate the line total independently of future product changes.

## Relationships

```text
Manufacturer 1 ───── 0..* Product
Product      1 ───── 0..* OrderLine
Order        1 ───── 0..* OrderLine (composition; Order owns the lines)
```

A product has one manufacturer. An order may contain products from multiple
manufacturers. An order line captures the product and manufacturer identifiers plus
the commercial data at the time the line is created; it does not make the order depend
on a live catalog lookup.

## Domain invariants

- Identifiers and required names are non-empty after whitespace normalization.
- Monetary values use `Decimal`, never binary floating-point arithmetic; prices are
  non-negative and finite.
- Quantities are positive integers; booleans are not valid quantities.
- Product currency values are normalized to uppercase three-letter codes; order-line
  snapshots require that canonical form. The domain checks shape, not ISO 4217 membership.
- All lines in one order use the same currency; mixed-currency totals are rejected
  rather than converted implicitly.
- The order is the sole authority for adding/removing lines and calculating totals.
- Lifecycle rules (draft/editable versus submitted/locked) belong to `Order`, not to
  callers or presentation code.
- Invalid construction or an illegal domain operation fails explicitly with a
  meaningful exception.

## Order lifecycle

Orders start in `draft`. A non-empty draft may be submitted, and only a submitted
order may be approved. Draft and submitted orders may be cancelled. Approved and
cancelled orders are terminal states. Adding or removing products is permitted only
while the order is a draft; invalid transitions and edits raise
`InvalidOrderStateError`.

```text
DRAFT ── submit ──> SUBMITTED ── approve ──> APPROVED
  │                     │
  └──── cancel ─────────┴──── cancel ─────> CANCELLED
```

## Input validation boundary

External request data is structurally validated in `clean_code.validation.models`.
The contracts inherit from `MutableDomainModel` and use Pydantic v2 field
constraints. The package defines:

| Model | Input contract |
| --- | --- |
| `ProductInput` | Product identifier, name, nested manufacturer, unit price, and currency. |
| `OrderLineInput` | Product/manufacturer snapshot, positive quantity, unit price, and currency. |
| `OrderInput` | Order identifier and optional initial lines; defaults to an empty list. |

Shared field types in `clean_code.domain.types` describe non-empty text, currency
codes, non-negative monetary amounts, and positive strict integer quantities. The
common domain model configuration strips surrounding whitespace, validates
assignments, and rejects unknown fields.

Pydantic is responsible for input shape and basic structural constraints:

- required fields and non-empty strings;
- strict text and integer types (in particular, booleans and numeric strings are
  not accepted as quantities);
- positive quantities;
- finite, non-negative `Decimal` amounts, rejecting binary floats and booleans;
- currency normalization to uppercase and three-letter format validation;
- rejection of unrecognized fields.

A currency's three-letter shape does not establish that it is an assigned ISO 4217
code. Likewise, successful Pydantic validation does not imply that a requested
operation is valid in the current order state.

### Responsibilities that remain in the domain

Pydantic validation is not a replacement for domain invariants. Domain objects
must remain correct when constructed directly, from tests, from another
application adapter, or from any caller that bypasses the request models.
Accordingly, the domain continues to enforce:

- entity and value-object invariants on construction;
- valid manufacturer/product relationships and immutable product snapshots;
- order-wide currency consistency and rejection of conflicting snapshots for
  the same product identifier;
- aggregate ownership of order lines and correct total calculation;
- lifecycle rules, including non-empty submission, permitted state transitions,
  and prohibiting edits outside the draft state.

Application services should not move these business rules into Pydantic validators,
nor assume that successful request validation makes every domain operation valid.
The domain remains the final authority and must reject an invalid operation
independently.

## Explicit conversions between boundary and domain

Conversions are methods of the input contracts in `clean_code.validation.models`.
`to_domain()` creates a domain object through its constructor, and the
`from_domain()` class methods create validated input representations from domain
objects. The methods live on the input contracts rather than on the domain models
because the dependency points from `validation` to `domain`: domain models never
import request contracts.

For orders, `OrderInput.to_domain()` reconstructs each product snapshot with
`OrderLineInput.to_product()` and passes it to `Order.add_product`. This
intentionally reuses aggregate checks for currency consistency and conflicting
snapshots instead of duplicating them in the input contract.
`OrderInput` is an order-creation contract, not a complete serialization of order
lifecycle state: converting an existing order to input preserves its ID and lines,
but not its status. Mapping that input back creates a new draft.

### Example: validate external data and map it into the domain

```python
from decimal import Decimal

from clean_code.validation import ProductInput

payload = {
    "product_id": "widget-001",
    "name": "Widget",
    "manufacturer": {"manufacturer_id": "acme", "name": "Acme Ltd."},
    "unit_price": "12.50",
    "currency": "pln",
}

request = ProductInput.model_validate(payload)
product = request.to_domain()

assert product.unit_price == Decimal("12.50")
assert product.currency == "PLN"
```

Invalid input raises Pydantic's `ValidationError`. A structurally valid request
may still fail during conversion or a later domain operation if it conflicts with
existing aggregate state or business invariants.

## SOLID / Clean Code decisions

- **SRP:** manufacturer and product own their identity and validated data; order lines
  own immutable commercial snapshots; `Order` owns the collection and lifecycle.
- **Entity identity:** `Manufacturer`, `Product`, and `Order` use the
  `clean_code.base.Entity` mixin, which defines equality and hashing once. Each entity
  implements only `_identity()`, returning its stable identifier, so descriptive and
  commercial fields do not redefine identity. Entities of different types are never
  equal, even with the same identifier. `Order` is mutable, but its identifier is a
  frozen field, so its hash stays stable while lines and status change. Value
  objects such as `OrderLine` keep Pydantic's field-by-field equality.
- **DIP / dependency direction:** domain rules depend on standard-library values
  and other domain models; Pydantic is the validation mechanism for domain fields,
  not an infrastructure integration.
- **LSP / ISP:** public APIs are small and explicitly typed. No speculative interfaces
  are introduced without a genuine substitution boundary.
- **Encapsulation:** order lines are exposed as a tuple snapshot; only `Order` methods
  can change its internal collection or status through the supported public API.
- **Immutability:** manufacturer, product, and order-line objects are frozen Pydantic
  snapshots. `Order` remains mutable because it is the lifecycle-owning aggregate.
- **Determinism:** monetary calculations use `Decimal`; domain methods have no external
  side effects.

## Implemented package layout

```text
src/clean_code/
├── __init__.py
├── base.py
├── base_test.py
├── domain/
│   ├── __init__.py
│   ├── types.py
│   ├── manufacturer.py
│   ├── manufacturer_test.py
│   ├── product.py
│   ├── product_test.py
│   ├── order_line.py
│   ├── order_line_test.py
│   ├── order_status.py
│   ├── order.py
│   └── order_test.py
├── validation/
│   ├── __init__.py
│   ├── models.py
│   └── models_test.py
├── application/
│   ├── __init__.py
│   ├── errors.py
│   ├── repositories.py
│   ├── product_service.py
│   ├── product_service_test.py
│   ├── order_service.py
│   └── order_service_test.py
├── infrastructure/
│   ├── __init__.py
│   ├── in_memory.py
│   └── in_memory_test.py
└── api/
    ├── __init__.py
    ├── app.py
    ├── error_handlers.py
    ├── responses.py
    ├── product_controller.py
    ├── product_controller_test.py
    ├── order_controller.py
    └── order_controller_test.py
```

Tests follow the `*_test.py` convention and are colocated with the modules they
exercise. Pytest is configured to discover tests under `src/clean_code`; Ruff and
strict mypy checks target the same tree. Run the checks from the repository root:

```bash
python -m pytest src/clean_code
ruff check src/clean_code
ruff format --check src/clean_code
mypy src/clean_code
```

GitHub Actions runs these checks on Python 3.15. This document describes the
implemented modules and public API, rather than a future implementation plan.
