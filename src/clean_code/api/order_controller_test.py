import pytest
from fastapi.testclient import TestClient

from clean_code.api import create_app


def line_payload(product_id: str, currency: str = "USD") -> dict[str, object]:
    return {
        "product_id": product_id,
        "product_name": product_id.title(),
        "manufacturer_id": "acme",
        "manufacturer_name": "Acme Ltd.",
        "quantity": 1,
        "unit_price": "2.50",
        "currency": currency,
    }


@pytest.fixture
def client() -> TestClient:
    client = TestClient(create_app())
    client.post(
        "/products",
        json={
            "product_id": "widget",
            "name": "Widget",
            "manufacturer": {"manufacturer_id": "acme", "name": "Acme Ltd."},
            "unit_price": "2.50",
            "currency": "USD",
        },
    )
    client.post("/orders", json={"order_id": "order-1"})
    return client


def test_create_order_returns_empty_draft(client: TestClient) -> None:
    response = client.post("/orders", json={"order_id": "order-2"})

    assert response.status_code == 201
    assert response.json() == {
        "order_id": "order-2",
        "status": "draft",
        "currency": None,
        "total": "0",
        "lines": [],
    }


def test_create_order_with_initial_lines(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={"order_id": "order-2", "lines": [line_payload("gadget")]},
    )

    assert response.status_code == 201
    assert response.json()["total"] == "2.50"
    assert response.json()["lines"][0]["product_id"] == "gadget"


def test_create_order_with_mixed_currencies_returns_422(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={
            "order_id": "order-2",
            "lines": [line_payload("gadget"), line_payload("gizmo", "EUR")],
        },
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": "all products in an order must use the same currency"
    }


def test_create_duplicate_order_returns_409(client: TestClient) -> None:
    response = client.post("/orders", json={"order_id": "order-1"})

    assert response.status_code == 409


def test_get_unknown_order_returns_404(client: TestClient) -> None:
    assert client.get("/orders/missing").status_code == 404


def test_add_line_uses_catalog_product(client: TestClient) -> None:
    response = client.post(
        "/orders/order-1/lines", json={"product_id": "widget", "quantity": 2}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "USD"
    assert body["total"] == "5.00"
    assert body["lines"][0]["total"] == "5.00"
    assert client.get("/orders/order-1").json() == body


def test_add_line_defaults_quantity_to_one(client: TestClient) -> None:
    response = client.post("/orders/order-1/lines", json={"product_id": "widget"})

    assert response.json()["lines"][0]["quantity"] == 1


def test_add_unknown_product_returns_404(client: TestClient) -> None:
    response = client.post("/orders/order-1/lines", json={"product_id": "missing"})

    assert response.status_code == 404


@pytest.mark.parametrize("quantity", [0, -1, True, "2"])
def test_add_line_rejects_invalid_quantity(
    client: TestClient, quantity: object
) -> None:
    response = client.post(
        "/orders/order-1/lines", json={"product_id": "widget", "quantity": quantity}
    )

    assert response.status_code == 422


def test_remove_line_returns_updated_order(client: TestClient) -> None:
    client.post("/orders/order-1/lines", json={"product_id": "widget"})

    response = client.delete("/orders/order-1/lines/widget")

    assert response.status_code == 200
    assert response.json()["lines"] == []


def test_remove_missing_line_returns_404(client: TestClient) -> None:
    assert client.delete("/orders/order-1/lines/widget").status_code == 404


def test_order_lifecycle(client: TestClient) -> None:
    client.post("/orders/order-1/lines", json={"product_id": "widget"})

    assert client.post("/orders/order-1/submit").json()["status"] == "submitted"
    assert client.post("/orders/order-1/approve").json()["status"] == "approved"


def test_cancel_order(client: TestClient) -> None:
    assert client.post("/orders/order-1/cancel").json()["status"] == "cancelled"


def test_submit_empty_order_returns_409(client: TestClient) -> None:
    response = client.post("/orders/order-1/submit")

    assert response.status_code == 409
    assert response.json() == {"detail": "an empty order cannot be submitted"}


def test_editing_submitted_order_returns_409(client: TestClient) -> None:
    client.post("/orders/order-1/lines", json={"product_id": "widget"})
    client.post("/orders/order-1/submit")

    response = client.post("/orders/order-1/lines", json={"product_id": "widget"})

    assert response.status_code == 409
