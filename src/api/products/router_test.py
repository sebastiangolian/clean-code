from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

PayloadFactory = Callable[..., dict[str, object]]


def test_create_product_returns_created_product(
    client: TestClient, make_product_payload: PayloadFactory
) -> None:
    payload = make_product_payload(price="12.50", currency="pln")

    response = client.post("/products", json=payload)

    assert response.status_code == 201
    assert response.json() == payload | {"currency": "PLN"}


def test_get_product_returns_stored_product(
    client: TestClient, make_product_payload: PayloadFactory
) -> None:
    client.post("/products", json=make_product_payload(price="12.50"))

    response = client.get("/products/widget")

    assert response.status_code == 200
    assert response.json()["unit_price"] == "12.50"


def test_amounts_are_returned_with_two_decimal_places(
    client: TestClient, make_product_payload: PayloadFactory
) -> None:
    response = client.post("/products", json=make_product_payload(price="12.5"))

    assert response.json()["unit_price"] == "12.50"


def test_get_unknown_product_returns_404(client: TestClient) -> None:
    response = client.get("/products/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "product 'missing' was not found"}


def test_create_duplicate_product_returns_409(
    client: TestClient, make_product_payload: PayloadFactory
) -> None:
    client.post("/products", json=make_product_payload())

    response = client.post("/products", json=make_product_payload())

    assert response.status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"unit_price": 12.5},
        {"unit_price": "2.555"},
        {"currency": "PL"},
        {"name": " "},
        {"unexpected": True},
    ],
)
def test_create_product_rejects_invalid_payload(
    client: TestClient, make_product_payload: PayloadFactory, change: dict[str, object]
) -> None:
    response = client.post("/products", json=make_product_payload() | change)

    assert response.status_code == 422


def test_delete_product_removes_it_from_catalog(
    client: TestClient, make_product_payload: PayloadFactory
) -> None:
    client.post("/products", json=make_product_payload())

    response = client.delete("/products/widget")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/products/widget").status_code == 404


def test_delete_unknown_product_returns_404(client: TestClient) -> None:
    response = client.delete("/products/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "product 'missing' was not found"}
