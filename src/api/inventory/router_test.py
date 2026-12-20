import pytest
from fastapi.testclient import TestClient


def test_restock_returns_stock_levels(client: TestClient) -> None:
    client.post("/inventory/widget/restock", json={"quantity": 3})

    response = client.post("/inventory/widget/restock", json={"quantity": 2})

    assert response.status_code == 200
    assert response.json() == {
        "product_id": "widget",
        "on_hand": 5,
        "reserved": 0,
        "available": 5,
    }
    assert client.get("/inventory/widget").json() == response.json()


def test_get_stock_of_unknown_product_returns_404(client: TestClient) -> None:
    response = client.get("/inventory/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "no stock for product 'missing'"}


@pytest.mark.parametrize("payload", [{"quantity": 0}, {"quantity": "2"}, {}])
def test_restock_rejects_invalid_quantity(
    client: TestClient, payload: dict[str, object]
) -> None:
    response = client.post("/inventory/widget/restock", json=payload)

    assert response.status_code == 422
