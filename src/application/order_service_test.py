from collections.abc import Callable
from decimal import Decimal

import pytest

from application import (
    AlreadyExistsError,
    NotFoundError,
    OrderService,
    RequestedItem,
)
from domain import (
    InvalidOrderStateError,
    Money,
    OrderItemNotFoundError,
    OrderStatus,
    Product,
)
from infrastructure import (
    InMemoryOrderRepository,
    InMemoryProductRepository,
)


@pytest.fixture
def service(make_product: Callable[..., Product]) -> OrderService:
    products = InMemoryProductRepository()
    products.save(make_product())
    service = OrderService(InMemoryOrderRepository(), products)
    service.create("order-1")
    return service


def test_create_rejects_duplicate_order_id(service: OrderService) -> None:
    with pytest.raises(AlreadyExistsError, match="order-1"):
        service.create("order-1")


def test_create_adds_items_from_catalog(service: OrderService) -> None:
    order = service.create("order-2", [RequestedItem("widget", 2)])

    assert order.total == Money(amount=Decimal("5.00"), currency="USD")
    assert service.get("order-2").items == order.items


def test_create_rejects_unknown_product_without_saving(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="product 'missing'"):
        service.create("order-2", [RequestedItem("missing", 1)])

    with pytest.raises(NotFoundError):
        service.get("order-2")


def test_get_rejects_unknown_order(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="missing"):
        service.get("missing")


def test_add_item_persists_item_from_catalog(service: OrderService) -> None:
    service.add_item("order-1", "widget", 2)

    order = service.get("order-1")
    assert [(item.product_id, item.quantity) for item in order.items] == [("widget", 2)]
    assert order.total == Money(amount=Decimal("5.00"), currency="USD")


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


def test_cancel_is_persisted(service: OrderService) -> None:
    service.cancel("order-1")

    assert service.get("order-1").status is OrderStatus.CANCELLED


def test_rejected_lifecycle_change_leaves_stored_order_unchanged(
    service: OrderService,
) -> None:
    with pytest.raises(InvalidOrderStateError):
        service.approve("order-1")

    assert service.get("order-1").status is OrderStatus.DRAFT
