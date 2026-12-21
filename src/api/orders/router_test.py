import logging
from collections.abc import Callable
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from api import create_app
from infrastructure import InMemoryCustomerRepository


def item_payload(product_id: str = "widget", quantity: object = 1) -> dict[str, object]:
    return {"product_id": product_id, "quantity": quantity}


@pytest.fixture
def client(
    client: TestClient, make_product_payload: Callable[..., dict[str, object]]
) -> TestClient:
    for product_id, currency in [("widget", "USD"), ("gadget", "USD"), ("euro", "EUR")]:
        client.post(
            "/products", json=make_product_payload(product_id, currency=currency)
        )
        client.post(f"/inventory/{product_id}/restock", json={"quantity": 10})
    client.post("/orders", json={"customer_id": "customer-1"})
    return client


def test_create_order_returns_empty_draft(client: TestClient) -> None:
    response = client.post("/orders", json={"customer_id": "customer-1"})

    assert response.status_code == 201
    assert response.json() == {
        "order_id": "order-2",
        "customer_id": "customer-1",
        "status": "draft",
        "currency": None,
        "subtotal": "0.00",
        "discount": "0.00",
        "total": "0.00",
        "items": [],
        "shipping_address": None,
    }


def test_create_order_with_initial_items(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={"customer_id": "customer-1", "items": [item_payload("gadget")]},
    )

    assert response.status_code == 201
    assert response.json()["total"] == "2.50"
    assert response.json()["items"][0]["product_id"] == "gadget"


def test_create_order_with_mixed_currencies_returns_422(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={
            "customer_id": "customer-1",
            "items": [item_payload("widget"), item_payload("euro")],
        },
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": "all products in an order must use the same currency"
    }


def test_client_cannot_choose_order_id(client: TestClient) -> None:
    response = client.post(
        "/orders", json={"customer_id": "customer-1", "order_id": "custom"}
    )

    assert response.status_code == 422


def test_get_unknown_order_returns_404(client: TestClient) -> None:
    assert client.get("/orders/missing").status_code == 404


def test_add_item_uses_catalog_product(client: TestClient) -> None:
    response = client.post(
        "/orders/order-1/items", json={"product_id": "widget", "quantity": 2}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["currency"] == "USD"
    assert body["total"] == "5.00"
    assert body["items"][0]["total"] == "5.00"
    assert client.get("/orders/order-1").json() == body


def test_add_item_defaults_quantity_to_one(client: TestClient) -> None:
    response = client.post("/orders/order-1/items", json={"product_id": "widget"})

    assert response.json()["items"][0]["quantity"] == 1


def test_deleted_product_stays_in_existing_orders_but_cannot_be_ordered(
    client: TestClient,
) -> None:
    order = client.post("/orders/order-1/items", json={"product_id": "widget"}).json()

    client.delete("/products/widget")

    assert client.get("/orders/order-1").json() == order
    response = client.post(
        "/orders", json={"customer_id": "customer-1", "items": [item_payload("widget")]}
    )
    assert response.status_code == 404


def test_add_unknown_product_returns_404(client: TestClient) -> None:
    response = client.post("/orders/order-1/items", json={"product_id": "missing"})

    assert response.status_code == 404


@pytest.mark.parametrize("quantity", [0, -1, True, "2"])
def test_add_item_rejects_invalid_quantity(
    client: TestClient, quantity: object
) -> None:
    response = client.post(
        "/orders/order-1/items", json={"product_id": "widget", "quantity": quantity}
    )

    assert response.status_code == 422


def test_remove_item_returns_updated_order(client: TestClient) -> None:
    client.post("/orders/order-1/items", json={"product_id": "widget"})

    response = client.delete("/orders/order-1/items/widget")

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_remove_missing_item_returns_404(client: TestClient) -> None:
    assert client.delete("/orders/order-1/items/widget").status_code == 404


def test_order_can_be_submitted_and_approved(client: TestClient) -> None:
    client.post("/orders/order-1/items", json={"product_id": "widget"})

    assert client.post("/orders/order-1/submit").json()["status"] == "submitted"
    assert client.post("/orders/order-1/approve").json()["status"] == "approved"


def test_submitted_order_reserves_stock(client: TestClient) -> None:
    client.post("/orders/order-1/items", json=item_payload(quantity=3))

    client.post("/orders/order-1/submit")

    assert client.get("/inventory/widget").json() == {
        "product_id": "widget",
        "on_hand": 10,
        "reserved": 3,
        "available": 7,
    }


def test_order_item_shows_missing_quantity(client: TestClient) -> None:
    client.post("/orders/order-1/items", json=item_payload(quantity=11))
    client.post("/orders/order-1/submit")

    assert client.get("/orders/order-1").json()["items"][0]["missing_quantity"] == 1


def test_cancelling_submitted_order_releases_stock(client: TestClient) -> None:
    client.post("/orders/order-1/items", json=item_payload(quantity=3))
    client.post("/orders/order-1/submit")

    client.post("/orders/order-1/cancel")

    assert client.get("/inventory/widget").json()["available"] == 10


def test_cancel_draft_order(client: TestClient) -> None:
    assert client.post("/orders/order-1/cancel").json()["status"] == "cancelled"


def test_submit_empty_order_returns_409(client: TestClient) -> None:
    response = client.post("/orders/order-1/submit")

    assert response.status_code == 409
    assert response.json() == {"detail": "an empty order cannot be submitted"}


def test_editing_submitted_order_returns_409(client: TestClient) -> None:
    client.post("/orders/order-1/items", json={"product_id": "widget"})
    client.post("/orders/order-1/submit")

    response = client.post("/orders/order-1/items", json={"product_id": "widget"})

    assert response.status_code == 409


def test_create_order_merges_repeated_items(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={
            "customer_id": "customer-1",
            "items": [item_payload(quantity=2), item_payload()],
        },
    )

    assert response.status_code == 201
    assert [item["quantity"] for item in response.json()["items"]] == [3]
    assert response.json()["total"] == "7.50"


@pytest.mark.parametrize("quantity", [0, True, "2"])
def test_create_order_rejects_invalid_item_quantity(
    client: TestClient, quantity: object
) -> None:
    response = client.post(
        "/orders",
        json={"customer_id": "customer-1", "items": [item_payload(quantity=quantity)]},
    )

    assert response.status_code == 422


def test_create_order_with_unknown_product_returns_404(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={"customer_id": "customer-1", "items": [item_payload("missing")]},
    )

    assert response.status_code == 404
    assert client.get("/orders/order-2").status_code == 404


def test_create_order_rejects_client_supplied_price(client: TestClient) -> None:
    item = item_payload() | {"unit_price": "0.00"}

    response = client.post(
        "/orders", json={"customer_id": "customer-1", "items": [item]}
    )

    assert response.status_code == 422


def test_default_app_generates_uuid_order_ids(
    customer_repository: InMemoryCustomerRepository,
) -> None:
    client = TestClient(create_app(customers=customer_repository))

    response = client.post("/orders", json={"customer_id": "customer-1"})

    assert UUID(response.json()["order_id"])


def test_order_events_are_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    client.post("/orders/order-1/items", json={"product_id": "widget"})

    with caplog.at_level(logging.INFO, logger="api.app"):
        client.post("/orders/order-1/submit")

    assert "OrderSubmitted" in caplog.text


def test_order_from_100_usd_gets_default_discount(
    client: TestClient, make_product_payload: Callable[..., dict[str, object]]
) -> None:
    client.post("/products", json=make_product_payload("premium", price="50.00"))

    response = client.post(
        "/orders",
        json={
            "customer_id": "customer-1",
            "items": [item_payload("premium", quantity=2)],
        },
    )

    body = response.json()
    assert (body["subtotal"], body["discount"], body["total"]) == (
        "100.00",
        "10.00",
        "90.00",
    )


def test_blocked_customer_cannot_submit_until_unblocked(client: TestClient) -> None:
    client.post("/orders/order-1/items", json={"product_id": "widget"})
    client.post("/customers/customer-1/block")

    response = client.post("/orders/order-1/submit")

    assert response.status_code == 409
    assert response.json() == {
        "detail": "customer 'customer-1' is blocked and cannot place orders"
    }
    client.post("/customers/customer-1/unblock")
    assert client.post("/orders/order-1/submit").json()["status"] == "submitted"
