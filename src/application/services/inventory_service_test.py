import pytest

from application import InventoryService
from domain.inventory import StockRequest
from domain.shared import NotFoundError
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


def test_reserve_reserves_what_is_in_stock_and_reports_what_is_missing(
    service: InventoryService,
) -> None:
    missing = service.reserve(
        "order-1",
        [
            StockRequest(product_id="widget", quantity=2),
            StockRequest(product_id="gadget", quantity=2),
            StockRequest(product_id="missing", quantity=1),
        ],
    )

    assert missing == {"gadget": 1, "missing": 1}
    assert service.get("widget").reservations == {"order-1": 2}
    assert service.get("gadget").reservations == {"order-1": 1}
    with pytest.raises(NotFoundError):
        service.get("missing")


def test_release_frees_reserved_stock_and_skips_unknown_products(
    service: InventoryService,
) -> None:
    service.reserve("order-1", [StockRequest(product_id="widget", quantity=2)])

    service.release("order-1", ["widget", "gadget", "missing"])

    assert service.get("widget").available == 5
