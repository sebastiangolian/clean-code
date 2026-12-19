import pytest
from fastapi.testclient import TestClient

from clean_code.api import create_app

PRODUCT_PAYLOAD = {
    "product_id": "widget",
    "name": "Widget",
    "manufacturer": {"manufacturer_id": "acme", "name": "Acme Ltd."},
    "unit_price": "12.50",
    "currency": "pln",
}


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_create_product_returns_created_product(client: TestClient) -> None:
    response = client.post("/products", json=PRODUCT_PAYLOAD)

    assert response.status_code == 201
    assert response.json() == {**PRODUCT_PAYLOAD, "currency": "PLN"}


def test_get_product_returns_stored_product(client: TestClient) -> None:
    client.post("/products", json=PRODUCT_PAYLOAD)

    response = client.get("/products/widget")

    assert response.status_code == 200
    assert response.json()["unit_price"] == "12.50"


def test_get_unknown_product_returns_404(client: TestClient) -> None:
    response = client.get("/products/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "product 'missing' was not found"}


def test_create_duplicate_product_returns_409(client: TestClient) -> None:
    client.post("/products", json=PRODUCT_PAYLOAD)

    response = client.post("/products", json=PRODUCT_PAYLOAD)

    assert response.status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"unit_price": 12.5},
        {"currency": "PL"},
        {"name": " "},
        {"unexpected": True},
    ],
)
def test_create_product_rejects_invalid_payload(
    client: TestClient, change: dict[str, object]
) -> None:
    response = client.post("/products", json={**PRODUCT_PAYLOAD, **change})

    assert response.status_code == 422
