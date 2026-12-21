import pytest

from domain.inventory import StockItem
from domain.shared import BusinessRuleError


@pytest.fixture
def stock_item() -> StockItem:
    stock_item = StockItem("widget")
    stock_item.restock(10)
    return stock_item


def test_new_stock_item_is_empty() -> None:
    stock_item = StockItem("widget")

    assert (stock_item.on_hand, stock_item.reserved, stock_item.available) == (0, 0, 0)
    assert stock_item.version == 0
    assert stock_item.pull_events() == ()


def test_restock_adds_to_stock_on_hand(stock_item: StockItem) -> None:
    stock_item.restock(5)

    assert stock_item.on_hand == 15


@pytest.mark.parametrize("quantity", [0, -1, True])
def test_restock_rejects_invalid_quantity(stock_item: StockItem, quantity: int) -> None:
    with pytest.raises(BusinessRuleError, match="quantity"):
        stock_item.restock(quantity)


def test_reservation_lowers_available_stock(stock_item: StockItem) -> None:
    assert stock_item.reserve("order-1", 3) == 3
    assert stock_item.reserve("order-2", 7) == 7

    assert (stock_item.on_hand, stock_item.reserved, stock_item.available) == (
        10,
        10,
        0,
    )
    assert dict(stock_item.reservations) == {"order-1": 3, "order-2": 7}


def test_reservation_takes_only_what_is_available(stock_item: StockItem) -> None:
    stock_item.reserve("order-1", 8)

    assert stock_item.reserve("order-2", 3) == 2
    assert stock_item.reserve("order-3", 1) == 0
    assert dict(stock_item.reservations) == {"order-1": 8, "order-2": 2}


def test_repeated_reservation_returns_the_first_one(stock_item: StockItem) -> None:
    stock_item.reserve("order-1", 4)

    assert stock_item.reserve("order-1", 4) == 4
    assert stock_item.reserve("order-1", 6) == 4
    assert dict(stock_item.reservations) == {"order-1": 4}


@pytest.mark.parametrize(("order_id", "quantity"), [("", 1), ("order-1", 0)])
def test_reserve_rejects_invalid_values(
    stock_item: StockItem, order_id: str, quantity: int
) -> None:
    with pytest.raises(BusinessRuleError):
        stock_item.reserve(order_id, quantity)


def test_release_returns_stock_and_ignores_unknown_orders(
    stock_item: StockItem,
) -> None:
    stock_item.reserve("order-1", 4)

    stock_item.release("order-1")
    stock_item.release("missing")

    assert stock_item.available == 10


def test_restore_rebuilds_saved_state() -> None:
    stock_item = StockItem.restore("widget", 10, {"order-1": 4}, version=3)

    assert (stock_item.on_hand, stock_item.available, stock_item.version) == (10, 6, 3)


@pytest.mark.parametrize(
    ("on_hand", "reservations", "version", "message"),
    [
        (2, {"order-1": 3}, 1, "cannot exceed stock on hand"),
        (-1, {}, 1, "cannot exceed stock on hand"),
        (5, {"order-1": 0}, 1, "quantity"),
        (5, {}, -1, "version"),
    ],
)
def test_restore_rejects_inconsistent_stock(
    on_hand: int, reservations: dict[str, int], version: int, message: str
) -> None:
    with pytest.raises(BusinessRuleError, match=message):
        StockItem.restore("widget", on_hand, reservations, version=version)


def test_stock_item_identity_is_based_on_product_id() -> None:
    assert StockItem("widget") == StockItem.restore("widget", 3, {}, version=1)
