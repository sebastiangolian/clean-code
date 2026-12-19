from decimal import Decimal

import pytest
from pydantic import ValidationError

from domain import OrderStatus
from validation import OrderInput, ProductInput

PRODUCT_PAYLOAD = {
    "product_id": "widget",
    "name": "Widget",
    "manufacturer": {"manufacturer_id": "acme", "name": "Acme Ltd."},
    "unit_price": "12.50",
    "currency": "pln",
}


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


def test_product_input_converts_external_data_to_domain() -> None:
    product = ProductInput.model_validate(PRODUCT_PAYLOAD).to_domain()

    assert product.unit_price == Decimal("12.50")
    assert product.currency == "PLN"
    assert product.manufacturer.name == "Acme Ltd."


@pytest.mark.parametrize(
    "changes", [{"unit_price": 12.5}, {"unit_price": True}, {"unexpected": 1}]
)
def test_product_input_rejects_invalid_data(changes: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        ProductInput.model_validate(PRODUCT_PAYLOAD | changes)


def test_order_input_without_lines_creates_empty_draft() -> None:
    order = OrderInput.model_validate({"order_id": "order-1"}).to_domain()

    assert order.status is OrderStatus.DRAFT
    assert order.lines == ()


def test_order_input_adds_lines_through_aggregate() -> None:
    order = OrderInput.model_validate(
        {"order_id": "order-1", "lines": [line_payload(quantity=2), line_payload()]}
    ).to_domain()

    assert [(line.product_id, line.quantity) for line in order.lines] == [("widget", 3)]
    assert order.total == Decimal("7.50")


def test_order_input_leaves_business_rules_to_domain() -> None:
    request = OrderInput.model_validate(
        {"order_id": "order-1", "lines": [line_payload(), line_payload("euro", "EUR")]}
    )

    with pytest.raises(ValueError, match="same currency"):
        request.to_domain()


@pytest.mark.parametrize("quantity", [0, True, "2"])
def test_order_line_input_rejects_invalid_quantity(quantity: object) -> None:
    with pytest.raises(ValidationError):
        OrderInput.model_validate(
            {"order_id": "order-1", "lines": [line_payload(quantity=quantity)]}
        )
