from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from httpx2 import HTTPStatusError

PayloadFactory = Callable[..., dict[str, object]]


def test_order_goes_from_draft_with_discount_to_approval(
    api: TestClient, make_product_payload: PayloadFactory
) -> None:
    # Add products to the catalog
    api.post("/products", json=make_product_payload("widget", price="40"))
    api.post("/products", json=make_product_payload("gadget", price="25"))

    # Put products in stock
    api.post("/inventory/widget/restock", json={"quantity": 5})
    api.post("/inventory/gadget/restock", json={"quantity": 5})

    # Create an order below the discount threshold
    order = api.post(
        "/orders", json={"items": [{"product_id": "widget", "quantity": 2}]}
    ).json()
    order_id = order["order_id"]
    assert order["status"] == "draft"
    assert (order["subtotal"], order["discount"], order["total"]) == (
        "80.00",
        "0.00",
        "80.00",
    )

    # Add a product that crosses the discount threshold
    order = api.post(f"/orders/{order_id}/items", json={"product_id": "gadget"}).json()
    assert (order["subtotal"], order["discount"], order["total"]) == (
        "105.00",
        "10.50",
        "94.50",
    )

    # Submit the order
    order = api.post(f"/orders/{order_id}/submit").json()
    assert order["status"] == "submitted"

    # Check that the ordered products are reserved
    assert api.get("/inventory/widget").json() == {
        "product_id": "widget",
        "on_hand": 5,
        "reserved": 2,
        "available": 3,
    }

    # Try to change the submitted order
    with pytest.raises(HTTPStatusError) as error:
        api.post(f"/orders/{order_id}/items", json={"product_id": "widget"})
    assert error.value.response.json() == {
        "detail": "order cannot be modified while status is 'submitted'"
    }

    # Approve the order
    api.post(f"/orders/{order_id}/approve")

    # Check the approved order
    assert api.get(f"/orders/{order_id}").json() == {
        "order_id": order_id,
        "status": "approved",
        "currency": "USD",
        "subtotal": "105.00",
        "discount": "10.50",
        "total": "94.50",
        "items": [
            {
                "product_id": "widget",
                "product_name": "Widget",
                "manufacturer_id": "acme",
                "manufacturer_name": "Acme Ltd.",
                "quantity": 2,
                "unit_price": "40.00",
                "currency": "USD",
                "total": "80.00",
            },
            {
                "product_id": "gadget",
                "product_name": "Gadget",
                "manufacturer_id": "acme",
                "manufacturer_name": "Acme Ltd.",
                "quantity": 1,
                "unit_price": "25.00",
                "currency": "USD",
                "total": "25.00",
            },
        ],
    }


def test_order_without_enough_stock_is_cancelled_without_reservations(
    api: TestClient, make_product_payload: PayloadFactory
) -> None:
    # Add products to the catalog and put only one widget in stock
    api.post("/products", json=make_product_payload("widget", price="40"))
    api.post("/products", json=make_product_payload("gadget", price="25"))
    api.post("/inventory/widget/restock", json={"quantity": 1})
    api.post("/inventory/gadget/restock", json={"quantity": 5})

    # Order more widgets than are in stock
    order = api.post(
        "/orders",
        json={
            "items": [
                {"product_id": "gadget", "quantity": 1},
                {"product_id": "widget", "quantity": 2},
            ]
        },
    ).json()
    api.post(f"/orders/{order['order_id']}/submit")

    # Check that the order was cancelled
    assert api.get(f"/orders/{order['order_id']}").json()["status"] == "cancelled"

    # Check that no stock stayed reserved
    assert api.get("/inventory/gadget").json()["reserved"] == 0
    assert api.get("/inventory/widget").json()["reserved"] == 0
