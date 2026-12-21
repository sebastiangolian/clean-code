from collections.abc import Callable
from decimal import Decimal

import pytest

from application import OrderService, RequestedItem
from domain.catalog import Product
from domain.customers import CustomerBlockedError
from domain.ordering import (
    HasMinimumSubtotal,
    InvalidOrderStateError,
    OrderApproved,
    OrderItemNotFoundError,
    OrderStatus,
    OrderSubmitted,
    PercentageDiscount,
    PricingService,
    ProductSnapshot,
)
from domain.shared import Address, DomainEvent, Money, NotFoundError
from infrastructure import (
    InMemoryCustomerRepository,
    InMemoryEventBus,
    InMemoryOrderRepository,
    InMemoryProductRepository,
)


@pytest.fixture
def published() -> list[DomainEvent]:
    return []


@pytest.fixture
def service(
    make_product: Callable[..., Product],
    order_repository: InMemoryOrderRepository,
    customer_repository: InMemoryCustomerRepository,
    published: list[DomainEvent],
) -> OrderService:
    products = InMemoryProductRepository()
    products.save(make_product())
    bus = InMemoryEventBus()
    bus.subscribe(DomainEvent, published.append)
    service = OrderService(
        order_repository, products, customer_repository, bus, PricingService()
    )
    service.create("customer-1")
    return service


def test_create_assigns_id_from_repository(service: OrderService) -> None:
    assert service.create("customer-1").id == "order-2"


def test_create_adds_items_from_catalog(service: OrderService) -> None:
    order = service.create("customer-1", [RequestedItem("widget", 2)])

    assert order.subtotal == Money(amount=Decimal("5.00"), currency="USD")
    assert service.get("order-2").items == order.items


def test_create_rejects_unknown_product_without_saving(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="product 'missing'"):
        service.create("customer-1", [RequestedItem("missing", 1)])

    with pytest.raises(NotFoundError):
        service.get("order-2")


def test_get_rejects_unknown_order(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="missing"):
        service.get("missing")


def test_add_item_persists_item_from_catalog(service: OrderService) -> None:
    service.add_item("order-1", "widget", 2)

    order = service.get("order-1")
    assert [(item.product.id, item.quantity) for item in order.items] == [("widget", 2)]
    assert order.subtotal == Money(amount=Decimal("5.00"), currency="USD")


def test_add_item_rejects_unknown_product(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="product 'missing'"):
        service.add_item("order-1", "missing", 1)


def test_add_item_rejects_unknown_order(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="order 'missing'"):
        service.add_item("missing", "widget", 1)


def test_remove_item_persists_removal(service: OrderService) -> None:
    service.add_item("order-1", "widget", 1)

    service.remove_item("order-1", "widget")

    assert service.get("order-1").items == ()


def test_remove_item_rejects_missing_item(service: OrderService) -> None:
    with pytest.raises(OrderItemNotFoundError, match="no item for product 'widget'"):
        service.remove_item("order-1", "widget")


def test_lifecycle_changes_are_persisted(service: OrderService) -> None:
    service.add_item("order-1", "widget", 1)

    service.submit("order-1")
    assert service.get("order-1").status is OrderStatus.SUBMITTED

    service.approve("order-1")
    assert service.get("order-1").status is OrderStatus.APPROVED


def test_missing_stock_is_persisted(service: OrderService) -> None:
    service.add_item("order-1", "widget", 2)
    service.submit("order-1")

    service.record_missing_stock("order-1", {"widget": 1})

    assert service.get("order-1").items[0].missing_quantity == 1


def test_cancel_is_persisted(service: OrderService) -> None:
    service.cancel("order-1")

    assert service.get("order-1").status is OrderStatus.CANCELLED


def test_rejected_lifecycle_change_leaves_stored_order_unchanged(
    service: OrderService,
) -> None:
    with pytest.raises(InvalidOrderStateError):
        service.approve("order-1")

    assert service.get("order-1").status is OrderStatus.DRAFT


def test_lifecycle_changes_publish_domain_events(
    service: OrderService, published: list[DomainEvent]
) -> None:
    service.add_item("order-1", "widget", 2)
    service.submit("order-1")
    service.approve("order-1")

    assert published == [
        OrderSubmitted(
            order_id="order-1", total=Money(amount=Decimal("5.00"), currency="USD")
        ),
        OrderApproved(order_id="order-1"),
    ]


def test_rejected_change_publishes_nothing(
    service: OrderService, published: list[DomainEvent]
) -> None:
    with pytest.raises(InvalidOrderStateError):
        service.approve("order-1")

    assert published == []


def test_catalog_product_is_translated_into_ordering_snapshot(
    service: OrderService, make_snapshot: Callable[..., ProductSnapshot]
) -> None:
    order = service.add_item("order-1", "widget", 1)

    assert order.items[0].product == make_snapshot()


def test_submitted_order_keeps_its_price_when_discounts_change(
    make_product: Callable[..., Product],
    order_repository: InMemoryOrderRepository,
    customer_repository: InMemoryCustomerRepository,
) -> None:
    products = InMemoryProductRepository()
    products.save(make_product(price="10.00"))
    half_off = PercentageDiscount(
        percent=Decimal("50"),
        applies_to=HasMinimumSubtotal(Money(amount=Decimal("0"), currency="USD")),
    )
    before = OrderService(
        order_repository,
        products,
        customer_repository,
        InMemoryEventBus(),
        PricingService([half_off]),
    )
    order = before.create("customer-1", [RequestedItem("widget", 1)])
    before.submit(order.id)

    after = OrderService(
        order_repository,
        products,
        customer_repository,
        InMemoryEventBus(),
        PricingService(),
    )
    price = after.price(after.get(order.id))

    assert price is not None
    assert price.total == Money(amount=Decimal("5.00"), currency="USD")


def test_draft_is_priced_with_current_discounts_and_empty_draft_has_no_price(
    service: OrderService,
) -> None:
    assert service.price(service.get("order-1")) is None

    order = service.add_item("order-1", "widget", 2)

    assert service.price(order) is not None


def test_create_rejects_unknown_customer(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="customer 'missing'"):
        service.create("missing")

    with pytest.raises(NotFoundError):
        service.get("order-2")


def test_submit_fixes_the_customers_current_shipping_address(
    service: OrderService, customer_repository: InMemoryCustomerRepository
) -> None:
    new_address = Address(
        street="Oak Avenue 7", city="Shelbyville", postal_code="54321", country="US"
    )
    customer = customer_repository.get("customer-1")
    assert customer is not None
    customer_repository.save(customer.with_shipping_address(new_address))
    service.add_item("order-1", "widget", 1)

    service.submit("order-1")

    assert service.get("order-1").shipping_address == new_address


def test_blocked_customer_cannot_submit_an_order(
    service: OrderService, customer_repository: InMemoryCustomerRepository
) -> None:
    customer = customer_repository.get("customer-1")
    assert customer is not None
    customer_repository.save(customer.blocked())
    service.add_item("order-1", "widget", 1)

    with pytest.raises(CustomerBlockedError):
        service.submit("order-1")

    assert service.get("order-1").status is OrderStatus.DRAFT
