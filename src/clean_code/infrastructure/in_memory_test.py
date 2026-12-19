from decimal import Decimal

from clean_code.domain import Manufacturer, Order, OrderStatus, Product
from clean_code.infrastructure import (
    InMemoryOrderRepository,
    InMemoryProductRepository,
)


def make_product() -> Product:
    return Product(
        product_id="widget",
        name="Widget",
        manufacturer=Manufacturer(manufacturer_id="acme", name="Acme Ltd."),
        unit_price=Decimal("1"),
        currency="USD",
    )


def test_product_repository_returns_saved_product() -> None:
    repository = InMemoryProductRepository()
    product = make_product()

    repository.save(product)

    assert repository.get("widget") == product
    assert repository.get("missing") is None


def test_order_repository_returns_saved_state() -> None:
    repository = InMemoryOrderRepository()
    order = Order(order_id="order-1")
    order.add_product(make_product(), 2)
    order.submit()

    repository.save(order)
    stored = repository.get("order-1")

    assert stored is not None
    assert stored.status is OrderStatus.SUBMITTED
    assert stored.lines == order.lines
    assert repository.get("missing") is None


def test_order_repository_ignores_changes_that_were_not_saved() -> None:
    repository = InMemoryOrderRepository()
    repository.save(Order(order_id="order-1"))

    loaded = repository.get("order-1")
    assert loaded is not None
    loaded.cancel()

    stored = repository.get("order-1")
    assert stored is not None
    assert stored.status is OrderStatus.DRAFT
