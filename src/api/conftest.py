from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from api import create_app
from infrastructure import InMemoryOrderRepository


@pytest.fixture
def client(order_repository: InMemoryOrderRepository) -> TestClient:
    return TestClient(create_app(orders=order_repository))


@pytest.fixture
def product_payload() -> Callable[..., dict[str, object]]:
    def make(
        product_id: str = "widget", *, price: str = "2.50", currency: str = "USD"
    ) -> dict[str, object]:
        return {
            "product_id": product_id,
            "name": product_id.title(),
            "manufacturer": {"manufacturer_id": "acme", "name": "Acme Ltd."},
            "unit_price": price,
            "currency": currency,
        }

    return make
