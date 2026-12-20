# clean-code

A small Python 3.15 example of Clean Code, SOLID, DDD, and a layered
architecture: a framework-free domain of manufacturers, products, and orders,
exposed through a thin FastAPI layer that validates input with Pydantic v2.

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
infrastructure ───────────────────> domain (implements its repository protocols)
```

| Package | Responsibility |
| --- | --- |
| `api` | One package per feature (`products/`, `orders/`) with `router.py` and `schemas.py` (Pydantic request and response models); `fields.py` holds the shared Pydantic config and field types, `error_handlers.py` maps errors to HTTP codes, and `app.py` wires everything. No business rules. |
| `application` | `ProductService` and `OrderService` use cases, the `EventPublisher` port, `NotFoundError`, `AlreadyExistsError`. |
| `infrastructure` | In-memory repositories and event bus. Orders are stored as plain records (status and items) and rebuilt with `Order.restore()`, as a database adapter would, so a change is persisted only by `save()`. |
| `domain` | Split into bounded contexts: `catalog` (products), `ordering` (orders), and `shared` (the `Entity` and `AggregateRoot` bases, `Money`, validation helpers, base errors and events). Each context owns its aggregates, value objects, rules, and repository `Protocol`s, in one module per DDD building block (`aggregates.py` for aggregate roots, `value_objects.py`, `services.py`, `repositories.py`, `events.py`) plus `policies.py` and `specifications.py` for the Policy and Specification patterns, and `errors.py`. Plain Python only: frozen `dataclasses`, no third-party libraries. |

`create_app()` wires services to repositories and the event publisher and accepts
other implementations of each, so storage or messaging can change without touching
controllers or services. By default it logs every domain event.

## Domain

The domain is split into two bounded contexts that do not import each other and
share only the `shared` kernel. `ordering` has its own `ProductSnapshot` instead
of the catalog's `Product`; `OrderService` translates a catalog product into a
snapshot (an anti-corruption layer), so a change in the catalog model does not
leak into orders and the two contexts can later become separate services.

- `Product` and `Order` are aggregate roots: they inherit `AggregateRoot`, an
  `Entity` that also records domain events (`_record_event()`, `pull_events()`).
  `Entity` makes two instances equal when they have the same type and ID
  (`_identity()`); recorded events never affect equality. `Product` is immutable.
- Domain identifiers are named `id` (`product.id`, `order.id`); the API keeps
  prefixed names such as `product_id` in its JSON.
- `Manufacturer` is a value object describing the product; it has no lifecycle
  or repository of its own.
- `Money` is a value object holding an amount and a currency. Adding amounts in
  different currencies raises `BusinessRuleError`.
- `ProductSnapshot` (in `ordering`) is an immutable value object with the product
  data an order needs (name, manufacturer, unit price) as it was when added.
- `OrderItem` is an immutable value object: a `ProductSnapshot` and a quantity,
  compared field by field.
- `Order` gets its `id` from the order repository (`next_id()`); clients cannot
  choose it. It is a plain class: its items and status are private and change
  only through `add_item()`, `remove_item()`, and the lifecycle methods. Its
  `subtotal` (before discounts) is `Money`, or `None` while the order is empty.

Rules enforced by the domain:

- All items in an order use one currency.
- Adding a product again increases its quantity; different data under the same
  product ID is rejected.
- Quantities are positive integers; amounts are finite, non-negative `Decimal`
  values, and binary floats are rejected.
- Currencies are normalized to three uppercase letters.

```text
DRAFT ── submit() ──> SUBMITTED ── approve() ──> APPROVED
  │                       │
  └──── cancel() ─────────┴──── cancel() ──────> CANCELLED
```

Only drafts can be edited or submitted, and an empty order cannot be submitted.
Allowed transitions are declared in one table in `domain/ordering/aggregates.py`, so
a new status changes that table rather than several methods. Each transition
records a domain event (`OrderSubmitted` with the discounted total, `OrderApproved`,
`OrderCancelled`); `OrderService` publishes them through `EventPublisher` after
the order is saved, and a rejected change publishes nothing.
Domain errors derive from `DomainError`: invalid transitions raise
`InvalidOrderStateError`, and broken rules such as mixed currencies raise
`BusinessRuleError`. `Order.restore()` rebuilds a stored order and checks the same
rules.

### Pricing: a domain service and specifications

Discounts belong neither to `Order` nor to `Money`, so they live in a domain
service, `PricingService` (`domain/ordering/services.py`). It returns a
`PriceBreakdown` (subtotal, discount, total) from a list of `DiscountRule`s; the
sum of discounts never exceeds the subtotal. Discount rules are policies
(`domain/ordering/policies.py`): interchangeable rule objects that the service
applies without knowing their kind. `Order.submit(pricing)` takes the
service as an argument, so the submitted event carries the price after discounts.
`Order` depends only on the small `OrderPricing` protocol defined next to the
service in `services.py`; it imports the protocol for type checking only, which
avoids a circular import because the service itself uses `Order`.

`PercentageDiscount(percent, applies_to)` decides when it applies through a
specification. `Specification[T]` (`domain/shared/specifications.py`) combines with
`&`, `|`, and `~`; `ordering` provides `MinimumSubtotal` and
`ContainsManufacturer`, for example
`MinimumSubtotal(usd_100) & ~ContainsManufacturer("acme")`. Percentages are
rounded half up to cents. A new kind of discount is a new `DiscountRule`, with no
change to `PricingService`.

`create_app()` takes the discount rules; by default orders from 100 USD get 10%
off.

The API never exposes domain models: each feature has its own request and
response models, so the HTTP contract and the domain can change independently and
clients can send only the fields a request declares. Order items are requested by
`product_id` and `quantity`; product names, manufacturers, and prices always come
from the catalog.

Validation is split by responsibility. Pydantic in the API parses and normalizes
input: it strips whitespace, uppercases currencies, and rejects floats or unknown
fields. Domain objects are frozen dataclasses that check their invariants in
`__post_init__` and raise `BusinessRuleError`; they expect normalized values and
never transform them. Rules such as one currency per order stay in `Order`, so they
hold however the domain is called.

## HTTP API

| Method | Path | Body | Result |
| --- | --- | --- | --- |
| `POST` | `/products` | `CreateProductRequest` | `201` created product |
| `GET` | `/products/{product_id}` | — | product |
| `POST` | `/orders` | `CreateOrderRequest` (`items` of `product_id` + `quantity`) | `201` draft order with a generated `order_id` |
| `GET` | `/orders/{order_id}` | — | order |
| `POST` | `/orders/{order_id}/items` | `OrderItemRequest` (`product_id`, `quantity` = 1) | order with a catalog product added |
| `DELETE` | `/orders/{order_id}/items/{product_id}` | — | order without the item |
| `POST` | `/orders/{order_id}/submit`, `/approve`, `/cancel` | — | order in its new state |

Order responses contain `subtotal`, `discount`, and `total` (after discount).
Amounts are sent and returned as decimal strings such as `"12.50"`. Application
and domain errors are returned as `{"detail": "<message>"}`; an invalid request
body returns FastAPI's standard 422 response, where `detail` is a list of field
errors:

| Status | Cause |
| --- | --- |
| `404` | Unknown product or order (`NotFoundError`), or order item (`OrderItemNotFoundError`). |
| `409` | Duplicate product ID (`AlreadyExistsError`), or an operation not allowed in the order's current state (`InvalidOrderStateError`). |
| `422` | Invalid request body, or a broken business rule such as mixed currencies (`BusinessRuleError`). |

Any other exception is a bug and returns `500` without exposing its message.
