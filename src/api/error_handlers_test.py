from fastapi.testclient import TestClient

from api import create_app
from domain.catalog import Product, ProductRepository


class BrokenProductRepository(ProductRepository):
    def get(self, product_id: str) -> Product | None:
        raise ValueError("internal detail")

    def save(self, product: Product) -> None:
        raise ValueError("internal detail")

    def delete(self, product_id: str) -> None:
        raise ValueError("internal detail")


def test_unexpected_error_returns_500_without_details() -> None:
    client = TestClient(
        create_app(products=BrokenProductRepository()),
        raise_server_exceptions=False,
    )

    response = client.get("/products/widget")

    assert response.status_code == 500
    assert "internal detail" not in response.text
