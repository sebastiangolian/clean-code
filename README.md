# clean-code

A small Python 3.15 example of Clean Code, SOLID, and a layered architecture:
a Pydantic v2 domain of manufacturers, products, and orders, exposed through a
thin FastAPI layer.

## Quick start

```bash
make setup   # create .venv and install the project with dev tools
make run     # start the API on http://127.0.0.1:8000 (docs at /docs)
make check   # pytest, Ruff, and strict mypy, as in CI
make         # list all targets
```

Tests live next to the code they cover, in `*_test.py` files under `src/`.

## Layers

Dependencies point inwards only:

```text
api ────────────> application ──> domain
 └──> validation ───────────────> domain
infrastructure ──> application (implements its repository protocols)
```

| Package | Responsibility |
| --- | --- |
| `api` | FastAPI routers: parse requests, call services, map errors to HTTP codes. No business rules. |
| `validation` | Request models; `to_domain()` turns validated input into domain objects. |
| `application` | `ProductService` and `OrderService` use cases, repository `Protocol`s, `NotFoundError`, `AlreadyExistsError`. |
| `infrastructure` | In-memory repositories. Orders are stored as copies, so a change is persisted only by `save()`. |
| `domain` | Entities, value objects, the `Order` aggregate, and business rules. No framework or storage code. |
| `base` | `DomainModel` (shared Pydantic config) and the `Entity` mixin. |

`create_app()` wires services to repositories and accepts other repository
implementations, so storage can change without touching controllers or services.

## Domain

- `Manufacturer` and `Product` are immutable entities. `Entity` makes two
  instances equal when they have the same type and ID (`_identity()`).
- `OrderLine` is an immutable value object: a snapshot of the product at the
  moment it was added, compared field by field.
- `Order` is the aggregate root and an entity identified by `order_id`. Its lines
  and status change only through its methods.

Rules enforced by the domain:

- All lines in an order use one currency.
- Adding a product again increases its quantity; different data under the same
  product ID is rejected.
- Quantities are positive integers; prices are finite, non-negative `Decimal`
  values, and binary floats are rejected.
- Currencies are normalized to three uppercase letters.

```text
DRAFT ── submit() ──> SUBMITTED ── approve() ──> APPROVED
  │                       │
  └──── cancel() ─────────┴──── cancel() ──────> CANCELLED
```

Only drafts can be edited or submitted, and an empty order cannot be submitted.
Invalid transitions raise `InvalidOrderStateError`.

Pydantic validates the shape of the data. Business rules such as one currency per
order stay in `Order`, so they hold however the domain is called.

## HTTP API

| Method | Path | Body | Result |
| --- | --- | --- | --- |
| `POST` | `/products` | `ProductInput` | `201` created product |
| `GET` | `/products/{product_id}` | — | product |
| `POST` | `/orders` | `OrderInput` | `201` draft order, optionally with lines |
| `GET` | `/orders/{order_id}` | — | order |
| `POST` | `/orders/{order_id}/lines` | `AddOrderLineInput` | order with a catalog product added |
| `DELETE` | `/orders/{order_id}/lines/{product_id}` | — | order without the line |
| `POST` | `/orders/{order_id}/submit`, `/approve`, `/cancel` | — | order in its new state |

Amounts are sent and returned as decimal strings such as `"12.50"`. Errors are
returned as `{"detail": "..."}`:

| Status | Cause |
| --- | --- |
| `404` | Unknown product, order, or order line. |
| `409` | Duplicate ID, or an operation not allowed in the order's current state. |
| `422` | Invalid request body, or a broken business rule such as mixed currencies. |
