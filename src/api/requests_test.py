from decimal import Decimal

import pytest
from pydantic import ValidationError

from api.requests import AddOrderLineRequest, CreateOrderRequest
from domain import OrderStatus


def line_payload(
    product_id: str = "widget", currency: str = "USD", quantity: object = 1
) -> dict[str, object]:
    return {
        "product_id": product_id,
        "product_name": product_id.title(),
        "manufacturer_id": "acme",
        "manufacturer_name": "Acme Ltd.",
        "quantity": quantity,
        "unit_price": "2.50",
        "currency": currency,
    }


def test_create_order_request_without_lines_creates_empty_draft() -> None:
    order = CreateOrderRequest.model_validate({"order_id": "order-1"}).to_domain()

    assert order.status is OrderStatus.DRAFT
    assert order.lines == ()


def test_create_order_request_adds_lines_through_aggregate() -> None:
    order = CreateOrderRequest.model_validate(
        {"order_id": "order-1", "lines": [line_payload(quantity=2), line_payload()]}
    ).to_domain()

    assert [(line.product_id, line.quantity) for line in order.lines] == [("widget", 3)]
    assert order.total == Decimal("7.50")


def test_create_order_request_leaves_business_rules_to_domain() -> None:
    request = CreateOrderRequest.model_validate(
        {"order_id": "order-1", "lines": [line_payload(), line_payload("euro", "EUR")]}
    )

    with pytest.raises(ValueError, match="same currency"):
        request.to_domain()


@pytest.mark.parametrize("quantity", [0, True, "2"])
def test_requests_reject_invalid_quantity(quantity: object) -> None:
    with pytest.raises(ValidationError):
        CreateOrderRequest.model_validate(
            {"order_id": "order-1", "lines": [line_payload(quantity=quantity)]}
        )
    with pytest.raises(ValidationError):
        AddOrderLineRequest.model_validate(
            {"product_id": "widget", "quantity": quantity}
        )
