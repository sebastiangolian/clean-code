from collections.abc import Callable

import pytest

from domain.catalog import Product
from domain.customers import Customer, Email
from domain.inventory import StockItem
from domain.ordering import Order, OrderStatus, PricingService, ProductSnapshot
from domain.shared import Address, ConcurrentChangeError
from infrastructure import (
    InMemoryCustomerRepository,
    InMemoryOrderRepository,
    InMemoryProductRepository,
    InMemoryStockItemRepository,
)

HOME = Address(
    street="Main Street 1", city="Springfield", postal_code="12345", country="US"
)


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
    order = Order("order-1", "customer-1")
    order.add_item(make_snapshot(), 2)
    order.submit(PricingService(), HOME)

    repository.save(order)
    stored = repository.get("order-1")

    assert stored is not None
    assert stored.status is OrderStatus.SUBMITTED
    assert stored.items == order.items
    assert stored.agreed_price == order.agreed_price
    assert (stored.customer_id, stored.shipping_address) == ("customer-1", HOME)
    assert repository.get("missing") is None


def test_order_repository_ignores_changes_that_were_not_saved() -> None:
    repository = InMemoryOrderRepository()
    repository.save(Order("order-1", "customer-1"))

    loaded = repository.get("order-1")
    assert loaded is not None
    loaded.cancel()

    stored = repository.get("order-1")
    assert stored is not None
    assert stored.status is OrderStatus.DRAFT


def test_stock_repository_returns_saved_state_and_ignores_unsaved_changes() -> None:
    repository = InMemoryStockItemRepository()
    stock_item = StockItem("widget")
    stock_item.restock(10)
    stock_item.reserve("order-1", 4)
    repository.save(stock_item)

    loaded = repository.get("widget")
    assert loaded is not None
    loaded.release("order-1")

    stored = repository.get("widget")
    assert stored is not None
    assert (stored.on_hand, dict(stored.reservations)) == (10, {"order-1": 4})
    assert repository.get("missing") is None


def test_stock_repository_counts_versions() -> None:
    repository = InMemoryStockItemRepository()
    repository.save(StockItem("widget"))

    loaded = repository.get("widget")
    assert loaded is not None
    assert loaded.version == 1
    loaded.restock(5)
    repository.save(loaded)

    stored = repository.get("widget")
    assert stored is not None
    assert stored.version == 2


def test_stock_repository_rejects_saving_an_outdated_copy() -> None:
    repository = InMemoryStockItemRepository()
    repository.save(StockItem.restore("widget", 1, {}, version=0))
    first = repository.get("widget")
    second = repository.get("widget")
    assert first is not None and second is not None
    first.reserve("order-1", 1)
    second.reserve("order-2", 1)
    repository.save(first)

    with pytest.raises(ConcurrentChangeError, match="'widget' was changed"):
        repository.save(second)

    stored = repository.get("widget")
    assert stored is not None
    assert dict(stored.reservations) == {"order-1": 1}


def test_stock_repository_rejects_new_stock_item_for_existing_product() -> None:
    repository = InMemoryStockItemRepository()
    repository.save(StockItem("widget"))

    with pytest.raises(ConcurrentChangeError):
        repository.save(StockItem("widget"))


def test_customer_repository_returns_saved_customer_and_finds_by_email(
    make_customer: Callable[..., Customer],
) -> None:
    repository = InMemoryCustomerRepository()
    customer = make_customer()
    repository.save(customer)

    assert repository.get("customer-1") == customer
    assert repository.find_by_email(Email("JAN@example.com")) == customer
    assert repository.find_by_email(Email("anna@example.com")) is None
    assert repository.get("missing") is None
