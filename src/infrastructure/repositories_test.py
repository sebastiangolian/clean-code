from collections.abc import Callable

from domain.catalog import Product
from domain.ordering import Order, OrderStatus, PricingService, ProductSnapshot
from infrastructure import InMemoryOrderRepository, InMemoryProductRepository


def test_product_repository_returns_saved_product(
    make_product: Callable[..., Product],
) -> None:
    repository = InMemoryProductRepository()
    product = make_product()

    repository.save(product)

    assert repository.get("widget") == product
    assert repository.get("missing") is None


def test_product_repository_forgets_deleted_product(
    make_product: Callable[..., Product],
) -> None:
    repository = InMemoryProductRepository()
    repository.save(make_product())

    repository.delete("widget")

    assert repository.get("widget") is None


def test_order_repository_returns_saved_state(
    make_snapshot: Callable[..., ProductSnapshot],
) -> None:
    repository = InMemoryOrderRepository()
    order = Order("order-1")
    order.add_item(make_snapshot(), 2)
    order.submit(PricingService())

    repository.save(order)
    stored = repository.get("order-1")

    assert stored is not None
    assert stored.status is OrderStatus.SUBMITTED
    assert stored.items == order.items
    assert stored.price == order.price
    assert repository.get("missing") is None


def test_order_repository_ignores_changes_that_were_not_saved() -> None:
    repository = InMemoryOrderRepository()
    repository.save(Order("order-1"))

    loaded = repository.get("order-1")
    assert loaded is not None
    loaded.cancel()

    stored = repository.get("order-1")
    assert stored is not None
    assert stored.status is OrderStatus.DRAFT
