# clean-code

A small Python 3.15 example of Clean Code, SOLID, DDD, and a layered
architecture: a framework-free domain of products, customers, orders, and stock,
exposed through a thin FastAPI layer that validates input with Pydantic v2, with
a saga that reserves stock and emails that tell customers about their orders.

## Quick start

```bash
make setup   # create .venv and install the project with dev tools
make run     # start the API on http://127.0.0.1:8000 (docs at /docs)
make check   # unit and e2e tests, Ruff, import rules, and strict mypy, as in CI
make         # list all targets
```

Tests live next to the code they cover, in `*_test.py` files under `src/`.
End-to-end scenarios live in `src/e2e/`: they call the HTTP API of the app wired
as in production through `ApiClient` (`src/e2e/client.py`): one method per
endpoint, the API's own request and response models, and an error on any non-2xx
response (`make e2e`). The only difference from production is the email sender:
the scenarios pass `InMemoryEmailSender` to `create_app()` and check the emails it
kept.

## Contributing

Every change must follow Clean Code, SOLID, and DDD, since showing them is the
point of this project:

- **Clean Code**: names say in business words what the code does, functions are
  short and do one thing, and the code needs no comments to be understood.
- **SOLID**: a new discount rule or error is a new class, with no change to the
  code that uses it, and code depends on the domain's `Protocol`s, not on
  concrete infrastructure.
- **DDD**: business rules live in the domain, inside the aggregate they protect;
  bounded contexts do not import each other; the API and infrastructure only
  translate and store.
- **New aggregates start as frozen attrs classes**, with field validators and
  changes that return a new instance through `evolve()`, like `Product` and
  `Customer`. Use a plain class with private state only when an operation changes
  several things at once under rules that span them, as in `Order` (items,
  status, agreed price, and shipping address) and `StockItem` (stock on hand,
  reservations, and version).
- **Data classes are frozen attrs classes in every layer**, including service
  inputs such as `RequestedItem` and stored records; Pydantic is used only for
  HTTP request and response models in `api`.

A change ships with tests, and `make check` must pass. When a change knowingly
departs from these rules, record it in
[Deliberate simplifications](#deliberate-simplifications) with the reason and the
point at which it should be revisited.

## Layers

Dependencies point inwards only:

```text
api ──────────────> application ──> domain
api ──────────────────────────────> domain (maps domain objects to responses)
api/app.py ───────> infrastructure ─> domain (implements its repository protocols)
infrastructure ───> application (implements the EventPublisher, EventSubscriber, and EmailSender ports)
```

`make arch` (and CI) checks these rules with
[import-linter](https://github.com/seddonym/import-linter); the contracts are in
`pyproject.toml`:

- **Layers depend only inwards**: `api` → `infrastructure` → `application` →
  `domain`; a lower layer never imports a higher one. The only exceptions are the
  application-layer tests, which use the in-memory repositories, and they are
  listed by name.
- **Bounded contexts do not import each other**: `domain.catalog`,
  `domain.customers`, `domain.ordering`, and `domain.inventory` share only
  `domain.shared`.
- **Domain and application use no web frameworks**: no FastAPI, Pydantic,
  Starlette, Uvicorn, or HTTP client below the API.

`api/app.py` is the composition root: the only production module that imports
`infrastructure`, to wire concrete repositories and the event bus into the
services, and to subscribe the event handlers (logging, the stock reservation
saga, and the order emails).

| Package | Responsibility |
| --- | --- |
| `api` | One package per feature (`customers/`, `products/`, `orders/`, `inventory/`) with `router.py` and `schemas.py` (Pydantic request and response models); `fields.py` holds the shared Pydantic config and field types, `error_handlers.py` maps errors to HTTP codes, and `app.py` wires everything (the composition root). No business rules. |
| `application` | `services/` with the `CustomerService`, `ProductService`, `OrderService`, and `InventoryService` use cases, `sagas/` with the `StockReservationSaga` that connects ordering and inventory, `notifications/` with `OrderEmails`, the `RequestedItem` input of `OrderService`, the `EventPublisher`, `EventSubscriber`, `EventHandler`, and `EmailSender` ports, `AlreadyExistsError`. |
| `infrastructure` | In-memory repositories and event bus, and two email senders: `LoggingEmailSender`, the default, which only logs, and `InMemoryEmailSender`, which keeps sent messages for tests. Orders and stock are stored as plain records (an order's customer, status, items, agreed price, and shipping address; a product's stock on hand, reservations, and version) and rebuilt with `Order.restore()` and `StockItem.restore()`; customers, like products, are immutable and stored as they are, as a database adapter would, so a change is persisted only by `save()`. |
| `domain` | Split into bounded contexts: `catalog` (products), `customers` (customers), `ordering` (orders), `inventory` (stock and reservations), and `shared` (the `Entity` and `AggregateRoot` bases, `Money`, `Address`, validation helpers, base errors and events). Each context owns its aggregates, value objects, rules, and repository `Protocol`s, in one module per DDD building block (`aggregates.py` for aggregate roots, `value_objects.py`, `services.py`, `repositories.py`, `events.py`) plus `policies.py` and `specifications.py` for the Policy and Specification patterns, and `errors.py`. Value objects, events, specifications, `Product`, and `Customer` are frozen [attrs](https://www.attrs.org) classes; attrs is the only third-party library in the domain, and no web framework is allowed there. |

`create_app()` wires services to repositories and accepts other implementations of
each, and of `EmailSender`, so storage or email delivery can change without touching
controllers or services. It logs every
domain event.

## Domain

The domain is split into four bounded contexts that do not import each other and
share only the `shared` kernel. `ordering` has its own `ProductSnapshot` instead
of the catalog's `Product`; `OrderService` translates a catalog product into a
snapshot (an anti-corruption layer), so a change in the catalog model does not
leak into orders and the contexts can later become separate services.

- `Product`, `Customer`, `Order`, and `StockItem` are aggregate roots: they inherit `AggregateRoot`, an
  `Entity` that also records domain events (`_record_event()`, `pull_events()`).
  `AggregateRoot.__new__()` gives every new instance its own empty list of events,
  so aggregates, plain classes and frozen attrs classes alike, need no extra call.
  `Entity` makes two instances equal when they have the same type and ID
  (`_identity()`); recorded events never affect equality. `Product` and `Customer` are immutable.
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
  choose it. Every order belongs to a customer (`customer_id`). It is a plain class: its items and status are private and change
  only through `add_item()`, `remove_item()`, and the lifecycle methods. Its
  `subtotal` (before discounts) is `Money`, or `None` while the order is empty.
  On submit it keeps the `agreed_price` and the customer's current
  `shipping_address`, so later changes to the discount rules or to the
  customer's address do not change submitted or approved orders.

Rules enforced by the domain:

- All items in an order use one currency.
- Adding a product again increases its quantity; different data under the same
  product ID is rejected.
- Quantities are positive integers; amounts are finite, non-negative `Decimal`
  values with at most two decimal places, and binary floats are rejected.
- Currencies are three uppercase letters (the API uppercases them first).
- A submitted or approved order has an agreed price that matches its items, and
  gets its shipping address together with that price.

```text
DRAFT ── submit() ──> SUBMITTED ── approve() ──> APPROVED
  │                       │
  └──── cancel() ─────────┴──── cancel() ──────> CANCELLED
```

Only drafts can be edited or submitted, and `Order` itself rejects submitting an
empty order. Which status may move to which is declared in one table in
`domain/ordering/aggregates.py`, so changing the allowed transitions changes only
that table. Each transition
records a domain event (`OrderSubmitted` with the discounted total, `OrderApproved`,
`OrderCancelled`); `OrderService` publishes them through `EventPublisher` after
the order is saved, and a rejected change publishes nothing.
Errors derive from three categories in `domain.shared`, named after what went
wrong: `NotFoundError`, `ConflictError`, and `BusinessRuleError`. Invalid
transitions raise `InvalidOrderStateError`, a `ConflictError`; broken rules such
as mixed currencies raise `BusinessRuleError`. `Order.restore()` rebuilds a stored order and rejects a
corrupt record instead of repairing it: mixed currencies, a product listed twice,
or an agreed price that does not match the status or the items.

### Pricing: a domain service and specifications

Discounts belong neither to `Order` nor to `Money`, so they live in a domain
service, `PricingService` (`domain/ordering/services.py`). It returns a
`PriceBreakdown` from a list of `DiscountRule`s. `PriceBreakdown` holds the
subtotal and discount, derives `total`, and rejects a discount in another currency
or above the subtotal; the service caps the sum of discounts at the subtotal. Discount rules are policies
(`domain/ordering/policies.py`): interchangeable rule objects that the service
applies without knowing their kind. `Order.submit(pricing)` takes the
service as an argument and keeps the result, so the order and the submitted
event carry the price after discounts. An empty order has no price.
`Order` depends only on the small `OrderPricing` protocol, which is defined next
to `Order` in `aggregates.py`: the code that uses an abstraction owns it, and
`PricingService` in `services.py` implements it. This also keeps the dependency one
way, from `services.py` to `aggregates.py`, with no circular import.

`PercentageDiscount(percent, applies_to)` decides when it applies through a
specification. `Specification[T]` (`domain/shared/specifications.py`) combines with
`&`, `|`, and `~`; `ordering` provides `HasMinimumSubtotal` and
`ContainsProductsOf`, for example
`HasMinimumSubtotal(usd_100) & ~ContainsProductsOf("acme")`. Percentages are
rounded half up to cents. A new kind of discount is a new `DiscountRule`, with no
change to `PricingService`.

`DEFAULT_DISCOUNTS` in `policies.py` gives orders from 100 USD 10% off;
`create_app()` uses it unless it is given other discount rules.

### Customers

`customers` keeps one `Customer` aggregate per customer: name, `Email`, shipping
`Address`, and status. `Email` is a value object stored in lowercase, so
`Jan@Example.com` and `jan@example.com` are the same address; `Address` (street,
city, postal code, and a two-letter country code) lives in the shared kernel,
because ordering keeps it too. `Customer` is immutable, like `Product`: changing
the email or shipping address, blocking, and unblocking return a new customer
(`with_email()`, `with_shipping_address()`, `blocked()`, `unblocked()`), which
`CustomerService` saves.

A blocked customer can still fill an order, but cannot submit it:
`OrderService.submit()` loads the customer, calls `customer.ensure_can_order()`,
which raises `CustomerBlockedError` (a `ConflictError`), and passes the customer's
current address to `order.submit()`. Ordering stores only the customer's ID and
that copy of the address, so it never imports `customers`.

Emails are unique. The rule covers all customers, so no single aggregate can check
it: `CustomerService` asks `CustomerRepository.find_by_email()` before registering
a customer or changing an email, and raises `AlreadyExistsError`.

### Inventory and the stock reservation saga

`inventory` keeps one `StockItem` aggregate per product: stock on hand and the
quantity reserved for each order; `available` is on hand minus reserved.
`StockItem.reserve()` reserves as much of the request as is available and returns
that quantity, so an order can get part of what it asked for. An order reserves a
product once: asking again returns the first reservation and changes nothing.
`InventoryService.reserve()` returns the quantity missing for each product that
could not be reserved in full.

`StockItem` uses optimistic locking, because two orders can reserve the same
product at the same time. Each stock item has a `version`: the repository checks
that the version being saved is still the stored one, stores the change with the
next version, and otherwise raises `ConcurrentChangeError`, which the API returns as
`409`. A request that loses the race changes nothing and can be sent again; a saved
copy is outdated, so the next change starts by loading the stock item again.

Ordering and inventory never call each other. `StockReservationSaga` in the
application layer reacts to ordering's events and sends commands to both sides:

```text
OrderSubmitted ──> reserve stock ──> record missing stock on the order
OrderCancelled ──> release the order's reserved stock
```

The saga declares the events it handles in `subscribe_to(events)`, the method of
the `EventHandler` port, which takes the `EventSubscriber` port, so the application
layer does not depend on a concrete event bus. `create_app()` reads as three steps:
`_create_services()`, `_subscribe_event_handlers()`, which lists the event handlers
and subscribes each of them, and `_create_http_app()`. A new saga or notification
is a new `EventHandler` class plus one entry in that list.

The saga keeps whatever it reserved and passes the missing quantities to
`Order.record_missing_stock()`, which decides what happens next: each `OrderItem`
gets a `missing_quantity`, which the API returns with every order item, and the
order stays `submitted` with its agreed price unless nothing at all is in stock;
then it cancels itself. That cancellation is the saga's compensation: there is no
transaction across both contexts, so a failed step is undone by another command.
The saga translates order items into inventory's own `StockRequest`s, the same way
`OrderService` translates catalog products into snapshots.

The event bus is in-memory and synchronous, so the saga runs inside the request that
submitted the order. The response of `submit` still shows `submitted`, the state
the order had when the event was published; a later `GET` shows the outcome. With a
real message broker the saga would run asynchronously, and clients would read the
outcome the same way.

Brokers deliver events at least once, so the saga is idempotent: a repeated
`OrderSubmitted` reserves nothing new, one that arrives after the order was cancelled
is ignored, and releasing stock twice is harmless.

Known limitation: the order is saved before its events are published, and nothing
retries a failed handler. If the saga fails with an unexpected error, the request
returns 500 and the order stays `submitted` with no reservation. A production system
would store the events in the same transaction as the order (a transactional outbox)
and deliver them with retries.

### Order emails

`OrderEmails` in `application/notifications/` sends the customer an email when an
order is submitted, approved, or cancelled. Sending is a side effect, not a
business rule, so the domain knows nothing about it: the handler reacts to
ordering's events, reads the order and the customer through `OrderService` and
`CustomerService`, and sends an `EmailMessage` through the `EmailSender` port.

The confirmation lists the items, the total, the shipping address, and any
quantities that are not in stock. `OrderEmails` is subscribed after the saga and
reads the order's current state: an order the saga cancelled for lack of stock gets
only the cancellation email, and cancelling a draft sends nothing. A real mail
server is one more `EmailSender` adapter; the e2e tests pass `InMemoryEmailSender`
to `create_app()` and check what was sent.

The API never exposes domain models: each feature has its own request and
response models, so the HTTP contract and the domain can change independently and
clients can send only the fields a request declares. Order items are requested by
`product_id` and `quantity`; product names, manufacturers, and prices always come
from the catalog.

Validation is split by responsibility. Pydantic in the API parses and normalizes
input: it strips whitespace, uppercases currencies, and rejects floats or unknown
fields. Domain objects are frozen attrs classes. Each field declares its own check,
for example `quantity: int = field(validator=positive_quantity)`; the validators in
`domain/shared/validation.py` wrap the `require_*` helpers, so a broken rule still
raises `BusinessRuleError` with a readable message and the API answers 422. A rule
that spans several fields, such as a discount no larger than the subtotal in
`PriceBreakdown`, goes in `__attrs_post_init__`. Domain objects expect normalized values and
never transform them. Rules such as one currency per order stay in `Order`, so they
hold however the domain is called.

## Deliberate simplifications

Some textbook abstractions are left out on purpose, because they would add code
without solving a problem this project has. Each one has a point at which it
becomes worth adding:

| Simplification | Why it is enough now | Add the abstraction when |
| --- | --- | --- |
| `OrderService` translates a catalog `Product` into a `ProductSnapshot` in a private method that reads `ProductRepository`, instead of going through its own catalog port. | Both contexts run in one process, and the translation is a few lines. | The catalog becomes a separate service: ordering then needs a port with an adapter, for example an HTTP client. |
| `ProductService.create()` takes a `Product` that the API builds from the request, instead of a plain input such as `RequestedItem`. | The request already holds all product data, and creating a product has no logic beyond building it. | Products are created from another entry point too, such as a file import or a message consumer, or creation gains its own rules. |
| `StockReservationSaga` and `OrderEmails` depend on the application services (`OrderService`, `InventoryService`, `CustomerService`) directly, not on interfaces. | Each service has one implementation, and tests use the real services with in-memory repositories. | A handler has to work with another implementation, such as a remote inventory or customer service. |
| `Product`, `Customer`, and `StockItem` record no domain events, although `AggregateRoot` supports them. | Nothing reacts to product, customer, or stock changes yet. | Another context or a saga needs to react to them, for example to cancel the drafts of a blocked customer. |
| Unique emails are checked by reading the repository before saving, without a lock or a unique index. | The in-memory repository has no concurrent registrations in practice. | Customers are stored in a database: a unique index on the email then catches two registrations at the same time. |
| Emails are sent inside the request that changed the order, and a failure in the sender is not caught or retried. | The logging and in-memory senders cannot fail. | Emails go through a real mail server: sending then belongs after the transactional outbox, with retries, so a mail outage cannot fail an order. |
| The event bus is in memory and synchronous, with no transactional outbox (see the known limitation above). | Orders and events live in the same process memory, so a crash loses both together and they cannot drift apart. | Orders are stored in a database or events go through a message broker. |

## HTTP API

| Method | Path | Body | Result |
| --- | --- | --- | --- |
| `POST` | `/customers` | `RegisterCustomerRequest` (`name`, `email`, `shipping_address`) | `201` active customer with a generated `customer_id` |
| `GET` | `/customers/{customer_id}` | — | customer |
| `PUT` | `/customers/{customer_id}/email` | `ChangeEmailRequest` (`email`) | customer with the new email |
| `PUT` | `/customers/{customer_id}/shipping-address` | `AddressData` | customer with the new address; submitted orders keep theirs |
| `POST` | `/customers/{customer_id}/block`, `/unblock` | — | customer in its new status |
| `POST` | `/products` | `CreateProductRequest` | `201` created product |
| `GET` | `/products/{product_id}` | — | product |
| `DELETE` | `/products/{product_id}` | — | `204`; orders that already contain the product keep it |
| `POST` | `/orders` | `CreateOrderRequest` (`customer_id`, `items` of `product_id` + `quantity`) | `201` draft order with a generated `order_id` |
| `GET` | `/orders/{order_id}` | — | order |
| `POST` | `/orders/{order_id}/items` | `OrderItemRequest` (`product_id`, `quantity` = 1) | order with a catalog product added |
| `DELETE` | `/orders/{order_id}/items/{product_id}` | — | order without the item |
| `POST` | `/orders/{order_id}/submit`, `/approve`, `/cancel` | — | order in its new state; submitting fixes the shipping address and reserves stock, cancelling releases it |
| `GET` | `/inventory/{product_id}` | — | `on_hand`, `reserved`, and `available` stock |
| `POST` | `/inventory/{product_id}/restock` | `RestockRequest` (`quantity`) | stock after adding the quantity |

Order responses contain `subtotal`, `discount`, and `total` (after discount):
a draft is priced with the current discount rules, and a submitted order shows its
agreed price. `shipping_address` is `null` until the order is submitted.
Amounts are sent and returned as decimal strings and always have two decimal
places, such as `"12.50"`; a request amount with more than two is rejected. Application
and domain errors are returned as `{"detail": "<message>"}`; an invalid request
body returns FastAPI's standard 422 response, where `detail` is a list of field
errors. `error_handlers.py` maps only the three error categories, so a new error
needs no change in the API as long as it derives from the right one:

| Status | Cause |
| --- | --- |
| `404` | `NotFoundError`: unknown customer, product, order, product without stock, or order item (`OrderItemNotFoundError`). |
| `409` | `ConflictError`: duplicate product ID or customer email (`AlreadyExistsError`), a blocked customer submitting an order (`CustomerBlockedError`), an operation not allowed in the order's current state (`InvalidOrderStateError`), or stock changed by another request at the same time (`ConcurrentChangeError`). |
| `422` | Invalid request body, or `BusinessRuleError`: a broken business rule such as mixed currencies. |

Any other exception is a bug and returns `500` without exposing its message.
