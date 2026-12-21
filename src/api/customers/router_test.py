import pytest
from fastapi.testclient import TestClient

ADDRESS = {
    "street": "Main Street 1",
    "city": "Springfield",
    "postal_code": "12345",
    "country": "US",
}
NEW_ADDRESS = {
    "street": "Oak Avenue 7",
    "city": "Shelbyville",
    "postal_code": "54321",
    "country": "US",
}


def register(client: TestClient, email: str = "anna@example.com") -> dict[str, object]:
    response = client.post(
        "/customers",
        json={"name": "Anna Nowak", "email": email, "shipping_address": ADDRESS},
    )
    assert response.status_code == 201
    body: dict[str, object] = response.json()
    return body


def test_register_customer_returns_active_customer(client: TestClient) -> None:
    customer = register(client, email="Anna@Example.com")

    assert customer == {
        "customer_id": customer["customer_id"],
        "name": "Anna Nowak",
        "email": "anna@example.com",
        "shipping_address": ADDRESS,
        "status": "active",
    }
    assert client.get(f"/customers/{customer['customer_id']}").json() == customer


def test_register_customer_with_email_in_use_returns_409(client: TestClient) -> None:
    register(client)

    response = client.post(
        "/customers",
        json={
            "name": "Anna Kowalska",
            "email": "anna@example.com",
            "shipping_address": ADDRESS,
        },
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "changes",
    [{"email": "anna"}, {"shipping_address": ADDRESS | {"country": "USA"}}],
)
def test_register_customer_rejects_invalid_data(
    client: TestClient, changes: dict[str, object]
) -> None:
    payload: dict[str, object] = {
        "name": "Anna Nowak",
        "email": "anna@example.com",
        "shipping_address": ADDRESS,
    }
    payload |= changes

    response = client.post("/customers", json=payload)

    assert response.status_code == 422


def test_get_unknown_customer_returns_404(client: TestClient) -> None:
    assert client.get("/customers/missing").status_code == 404


def test_customer_changes_email_and_shipping_address(client: TestClient) -> None:
    customer_id = register(client)["customer_id"]

    client.put(f"/customers/{customer_id}/email", json={"email": "anna.n@example.com"})
    response = client.put(
        f"/customers/{customer_id}/shipping-address", json=NEW_ADDRESS
    )

    body = response.json()
    assert (body["email"], body["shipping_address"]) == (
        "anna.n@example.com",
        NEW_ADDRESS,
    )
