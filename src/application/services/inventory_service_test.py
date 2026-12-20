import pytest

from application import InventoryService, NotFoundError
from domain.inventory import InsufficientStockError, StockRequest
from infrastructure import InMemoryStockItemRepository


@pytest.fixture
def service() -> InventoryService:
    service = InventoryService(InMemoryStockItemRepository())
    service.restock("widget", 5)
    service.restock("gadget", 1)
    return service


def test_restock_creates_and_then_extends_stock(service: InventoryService) -> None:
    service.restock("widget", 3)

    assert service.get("widget").on_hand == 8


def test_get_rejects_product_without_stock(service: InventoryService) -> None:
    with pytest.raises(NotFoundError, match="no stock for product 'missing'"):
        service.get("missing")


def test_reserve_reserves_every_requested_product(service: InventoryService) -> None:
    service.reserve(
        "order-1",
        [
            StockRequest(product_id="widget", quantity=2),
            StockRequest(product_id="gadget", quantity=1),
        ],
    )

    assert service.get("widget").reservations == {"order-1": 2}
    assert service.get("gadget").reservations == {"order-1": 1}


@pytest.mark.parametrize("short_product_id", ["gadget", "missing"])
def test_reserve_reserves_nothing_when_one_product_has_not_enough_stock(
    service: InventoryService, short_product_id: str
) -> None:
    with pytest.raises(InsufficientStockError):
        service.reserve(
            "order-1",
            [
                StockRequest(product_id="widget", quantity=2),
                StockRequest(product_id=short_product_id, quantity=2),
            ],
        )

    assert service.get("widget").reserved == 0


def test_release_frees_reserved_stock_and_skips_unknown_products(
    service: InventoryService,
) -> None:
    service.reserve("order-1", [StockRequest(product_id="widget", quantity=2)])

    service.release("order-1", ["widget", "gadget", "missing"])

    assert service.get("widget").available == 5
