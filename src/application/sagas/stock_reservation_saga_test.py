from collections.abc import Callable

import pytest

from application import (
    InventoryService,
    OrderService,
    RequestedItem,
    StockReservationSaga,
)
from domain.catalog import Product
from domain.ordering import (
    OrderCancelled,
    OrderStatus,
    OrderSubmitted,
    PricingService,
)
from domain.shared import DomainEvent
from infrastructure import (
    InMemoryEventBus,
    InMemoryOrderRepository,
    InMemoryProductRepository,
    InMemoryStockItemRepository,
)


@pytest.fixture
def inventory() -> InventoryService:
    inventory = InventoryService(InMemoryStockItemRepository())
    inventory.restock("widget", 5)
    return inventory


@pytest.fixture
def published() -> list[DomainEvent]:
    return []


@pytest.fixture
def orders(
    make_product: Callable[..., Product],
    order_repository: InMemoryOrderRepository,
    inventory: InventoryService,
    published: list[DomainEvent],
) -> OrderService:
    products = InMemoryProductRepository()
    products.save(make_product("widget"))
    products.save(make_product("gadget"))
    events = InMemoryEventBus()
    orders = OrderService(order_repository, products, events, PricingService())
    events.subscribe(DomainEvent, published.append)
    StockReservationSaga(orders, inventory).subscribe_to(events)
    return orders


def test_submitted_order_reserves_stock(
    orders: OrderService, inventory: InventoryService
) -> None:
    order = orders.create([RequestedItem("widget", 2)])

    orders.submit(order.id)

    assert orders.get(order.id).status is OrderStatus.SUBMITTED
    assert inventory.get("widget").reservations == {order.id: 2}


@pytest.mark.parametrize(
    "items",
    [
        [RequestedItem("widget", 6)],
        [RequestedItem("widget", 1), RequestedItem("gadget", 1)],
    ],
)
def test_order_without_enough_stock_is_cancelled(
    orders: OrderService,
    inventory: InventoryService,
    published: list[DomainEvent],
    items: list[RequestedItem],
) -> None:
    order = orders.create(items)

    orders.submit(order.id)

    assert orders.get(order.id).status is OrderStatus.CANCELLED
    assert inventory.get("widget").reserved == 0
    assert [type(event) for event in published] == [OrderSubmitted, OrderCancelled]


def test_cancelling_submitted_order_releases_stock(
    orders: OrderService, inventory: InventoryService
) -> None:
    order = orders.create([RequestedItem("widget", 2)])
    orders.submit(order.id)

    orders.cancel(order.id)

    assert inventory.get("widget").available == 5


def test_cancelling_draft_leaves_stock_untouched(
    orders: OrderService, inventory: InventoryService
) -> None:
    order = orders.create([RequestedItem("widget", 2)])

    orders.cancel(order.id)

    assert inventory.get("widget").available == 5
