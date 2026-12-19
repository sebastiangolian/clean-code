from decimal import Decimal

import pytest

from application import (
    AlreadyExistsError,
    NotFoundError,
    OrderService,
    ProductService,
    RequestedLine,
)
from domain import (
    InvalidOrderStateError,
    Manufacturer,
    OrderStatus,
    Product,
)
from infrastructure import (
    InMemoryOrderRepository,
    InMemoryProductRepository,
)


@pytest.fixture
def product() -> Product:
    return Product(
        product_id="widget",
        name="Widget",
        manufacturer=Manufacturer(manufacturer_id="acme", name="Acme Ltd."),
        unit_price=Decimal("2.50"),
        currency="USD",
    )


@pytest.fixture
def service(product: Product) -> OrderService:
    products = ProductService(InMemoryProductRepository())
    products.create(product)
    service = OrderService(InMemoryOrderRepository(), products)
    service.create("order-1")
    return service


def test_create_rejects_duplicate_order_id(service: OrderService) -> None:
    with pytest.raises(AlreadyExistsError, match="order-1"):
        service.create("order-1")


def test_create_adds_lines_from_catalog(service: OrderService) -> None:
    order = service.create("order-2", [RequestedLine("widget", 2)])

    assert order.total == Decimal("5.00")
    assert service.get("order-2").lines == order.lines


def test_create_rejects_unknown_product_without_saving(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="product 'missing'"):
        service.create("order-2", [RequestedLine("missing", 1)])

    with pytest.raises(NotFoundError):
        service.get("order-2")


def test_get_rejects_unknown_order(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="missing"):
        service.get("missing")


def test_add_product_persists_line_from_catalog(service: OrderService) -> None:
    service.add_product("order-1", "widget", 2)

    order = service.get("order-1")
    assert [(line.product_id, line.quantity) for line in order.lines] == [("widget", 2)]
    assert order.total == Decimal("5.00")


def test_add_product_rejects_unknown_product(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="product 'missing'"):
        service.add_product("order-1", "missing", 1)


def test_add_product_rejects_unknown_order(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="order 'missing'"):
        service.add_product("missing", "widget", 1)


def test_remove_product_persists_removal(service: OrderService) -> None:
    service.add_product("order-1", "widget", 1)

    service.remove_product("order-1", "widget")

    assert service.get("order-1").lines == ()


def test_remove_product_rejects_missing_line(service: OrderService) -> None:
    with pytest.raises(NotFoundError, match="no line for product 'widget'"):
        service.remove_product("order-1", "widget")


def test_lifecycle_changes_are_persisted(service: OrderService) -> None:
    service.add_product("order-1", "widget", 1)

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
