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

## Intended package shape

```text
src/clean_code/domain/
    __init__.py
    manufacturer.py
    product.py
    order_line.py
    order.py
```

The package-level `__init__.py` will expose the supported public domain types.
This document records the design; subsequent implementation steps will add the
models, lifecycle behavior, tests, and public exports.
