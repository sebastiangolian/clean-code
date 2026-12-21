from fastapi.testclient import TestClient

from api import create_app
from domain.catalog import Product, ProductRepository
from domain.inventory import StockItem
from domain.shared import ConcurrentChangeError
from infrastructure import InMemoryStockItemRepository


class BrokenProductRepository(ProductRepository):
    def get(self, product_id: str) -> Product | None:
        raise ValueError("internal detail")

    def save(self, product: Product) -> None:
        raise ValueError("internal detail")

    def delete(self, product_id: str) -> None:
        raise ValueError("internal detail")


class RacingStockItemRepository(InMemoryStockItemRepository):
    def save(self, stock_item: StockItem) -> None:
        raise ConcurrentChangeError("stock of 'widget' was changed by another request")


def test_unexpected_error_returns_500_without_details() -> None:
    client = TestClient(
        create_app(products=BrokenProductRepository()),
        raise_server_exceptions=False,
    )

    response = client.get("/products/widget")

    assert response.status_code == 500
    assert "internal detail" not in response.text


def test_concurrent_change_returns_409() -> None:
    client = TestClient(create_app(stock_items=RacingStockItemRepository()))

    response = client.post("/inventory/widget/restock", json={"quantity": 1})

    assert response.status_code == 409
    assert response.json() == {
        "detail": "stock of 'widget' was changed by another request"
    }
