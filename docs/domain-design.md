# Domain module design

## Scope

The `clean_code.domain` package models the order, product, and manufacturer concepts.
It contains business rules only: no database, web framework, filesystem, network,
or other infrastructure dependencies.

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

## Initial invariants and boundaries

- Identifiers and required names are non-empty after whitespace normalization.
- Monetary values use `Decimal`, never binary floating-point arithmetic; prices are
  non-negative and currencies use a normalized ISO 4217-style three-letter code.
- Quantities are positive integers.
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

## SOLID / Clean Code decisions

- **SRP:** manufacturer and product own their identity and validated data; order lines
  own immutable commercial snapshots; `Order` owns the collection and lifecycle.
- **Entity identity:** `Manufacturer` and `Product` equality and hashing use their
  stable identifiers. Descriptive and commercial fields do not redefine identity.
- **OCP / DIP:** domain rules depend only on Python standard-library types and other
  domain models. Persistence, transport, clocks, and external services are absent.
- **LSP / ISP:** public APIs are small and explicitly typed. No speculative interfaces
  are introduced without a genuine substitution boundary.
- **Encapsulation:** order lines are exposed as a tuple snapshot; only `Order` methods
  can change its internal collection or status through the supported public API.
- **Immutability:** manufacturer, product, and order-line objects are frozen value
  snapshots. `Order` remains mutable because it is the lifecycle-owning aggregate.
- **Determinism:** monetary calculations use `Decimal`; domain methods have no external
  side effects.

## Implemented package and public API

The design above is implemented in `src/clean_code/domain/`:

```text
src/clean_code/domain/
    __init__.py
    manufacturer.py
    product.py
    order_line.py
    order_status.py
    order.py
```

Import the supported domain types from the package-level API:

```python
from decimal import Decimal

from clean_code.domain import (
    InvalidOrderStateError,
    Manufacturer,
    Order,
    OrderLine,
    OrderStatus,
    Product,
)

manufacturer = Manufacturer("acme", "Acme Ltd.")
product = Product("widget-001", "Widget", manufacturer, Decimal("12.50"), "PLN")
order = Order("order-2026-001")
order.add_product(product, quantity=2)
order.submit()
order.approve()
```

The implementation validates identifiers and required text, enforces positive
integer quantities (excluding booleans), and uses finite non-negative
`Decimal` amounts. Currency codes are normalized to uppercase three-letter
strings; the domain validates their shape, not membership in the ISO 4217
registry. An order rejects mixed currencies and conflicting snapshots for the
same product ID. Removing a missing product returns `False`; removing an
existing line returns `True`.

`Manufacturer`, `Product`, and `OrderLine` are frozen dataclasses.
`Order` is the mutable aggregate root and exposes its lines as a tuple snapshot.
Its lifecycle is represented by `OrderStatus`; invalid state operations raise
`InvalidOrderStateError`.

The module is covered by pytest tests for construction and validation, monetary
calculations, line aggregation and removal, lifecycle transitions, terminal
states, and interactions between manufacturers, products, and orders. Run the
complete suite and configured quality checks from the repository root:

```bash
python -m pytest
ruff check .
ruff format .
git diff --exit-code -- .
mypy
```

The `ruff format .` command applies the formatter, and the following
`git diff --exit-code -- .` command makes CI fail if formatting changed tracked
files, displaying the exact diff for diagnosis. This matches the formatting step
in `.github/workflows/ci.yml`. CI runs these checks on Python 3.15. This document
describes the implemented module and its current public API, rather than a future
implementation plan.


## Input validation boundary

External request data is validated in `clean_code.validation` with Pydantic v2.
Its `BaseModel` types describe the shape of incoming manufacturer, product,
order-line, and order data. This layer is responsible for:

- parsing and checking input types (including strict integer quantities);
- checking required fields, non-empty text, and rejecting unknown fields;
- normalizing presentation-independent input formats such as whitespace and
  three-letter uppercase currency codes;
- applying basic value constraints needed to safely accept input, such as
  positive quantities and finite, non-negative decimal amounts.

The validation package does not import `clean_code.domain`, and the domain
package does not import Pydantic. The boundary models are not domain entities
and do not own business decisions.

### Responsibilities that remain in the domain

Pydantic validation is not a replacement for domain invariants. Domain objects
must remain correct when constructed directly, from tests, from another
application adapter, or from any caller that bypasses the request models.
Accordingly, the domain continues to enforce:

- entity and value-object invariants on construction;
- product/manufacturer relationship validity and immutable product snapshots;
- order-wide currency consistency and rejection of conflicting snapshots for
  the same product identifier;
- aggregate ownership of order lines and correct total calculation;
- lifecycle rules, including non-empty submission, permitted state transitions,
  and prohibiting edits outside the draft state.

Application services are responsible for mapping validated request data into
domain objects. They should not move business rules into Pydantic validators,
nor assume that successful request validation makes every domain operation
valid. The domain remains the final authority and must reject an invalid
operation independently.


## Explicit boundary mappings

Application services use the conversion functions in `clean_code.validation.mapping`: `manufacturer_to_domain`, `product_to_domain`, `order_line_to_domain`, and `order_to_domain`, with matching `*_from_domain` functions for reverse representations. The mapping layer delegates invariant checks to domain constructors and `Order.add_product`; it does not duplicate order-wide currency, duplicate-snapshot, or lifecycle rules. `OrderInput` is an order-creation contract: converting a domain order to input preserves its identifier and line snapshots but does not serialize lifecycle status. Converting that input back creates a new draft.
