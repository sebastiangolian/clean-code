"""Tests for structural validation of external request data."""

from decimal import Decimal

import pytest
from pydantic import ValidationError

from clean_code.validation.models import (\n    ManufacturerInput,\n    OrderInput,\n    OrderLineInput,\n    ProductInput,\n)


def test_manufacturer_input_strips_required_text() -> None:
    data = ManufacturerInput(manufacturer_id=" acme ", name=" Acme Ltd. ")

    assert data.manufacturer_id == "acme"
    assert data.name == "Acme Ltd."


@pytest.mark.parametrize(
    "payload",
    [
        {"manufacturer_id": "", "name": "Acme"},
        {"manufacturer_id": " ", "name": "Acme"},
        {"manufacturer_id": "acme", "name": "\t"},
        {"manufacturer_id": "acme"},
        {"name": "Acme"},
    ],
)
def test_manufacturer_input_rejects_missing_or_blank_fields(
    payload: dict[str, str],
) -> None:
    with pytest.raises(ValidationError):
        ManufacturerInput.model_validate(payload)


def test_manufacturer_input_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        ManufacturerInput.model_validate(
            {"manufacturer_id": "acme", "name": "Acme", "region": "EU"}
        )


def test_product_input_validates_nested_manufacturer_and_normalizes_currency() -> None:
    data = ProductInput.model_validate(
        {
            "product_id": "widget",
            "name": "Widget",
            "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
            "unit_price": "12.50",
            "currency": " usd ",
        }
    )

    assert data.manufacturer.manufacturer_id == "acme"
    assert data.unit_price == Decimal("12.50")
    assert data.currency == "USD"


@pytest.mark.parametrize("price", ["-0.01", "-1", "NaN", "Infinity", "-Infinity"])
def test_product_input_rejects_negative_or_non_finite_price(price: str) -> None:
    with pytest.raises(ValidationError):
        ProductInput.model_validate(
            {
                "product_id": "widget",
                "name": "Widget",
                "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
                "unit_price": price,
                "currency": "USD",
            }
        )


@pytest.mark.parametrize("price", [1.25, True])
def test_product_input_rejects_binary_float_and_boolean_price(price: object) -> None:
    with pytest.raises(ValidationError):
        ProductInput.model_validate(
            {
                "product_id": "widget",
                "name": "Widget",
                "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
                "unit_price": price,
                "currency": "USD",
            }
        )


@pytest.mark.parametrize("currency", ["US", "USDD", "1SD", "PL€", ""])
def test_product_input_rejects_invalid_currency(currency: str) -> None:
    with pytest.raises(ValidationError):
        ProductInput.model_validate(
            {
                "product_id": "widget",
                "name": "Widget",
                "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
                "unit_price": "1.00",
                "currency": currency,
            }
        )


def test_order_line_input_accepts_positive_strict_integer_quantity() -> None:
    line = OrderLineInput.model_validate(
        {
            "product_id": "widget",
            "product_name": "Widget",
            "manufacturer_id": "acme",
            "manufacturer_name": "Acme",
            "quantity": 2,
            "unit_price": "0",
            "currency": "eur",
        }
    )

    assert line.quantity == 2
    assert line.unit_price == Decimal("0")
    assert line.currency == "EUR"


@pytest.mark.parametrize("quantity", [0, -1])
def test_order_line_input_rejects_non_positive_quantity(quantity: int) -> None:
    with pytest.raises(ValidationError):
        OrderLineInput.model_validate(
            {
                "product_id": "widget",
                "product_name": "Widget",
                "manufacturer_id": "acme",
                "manufacturer_name": "Acme",
                "quantity": quantity,
                "unit_price": "1.00",
                "currency": "USD",
            }
        )


@pytest.mark.parametrize("quantity", [True, 1.5, "2"])
def test_order_line_input_rejects_non_integer_quantity(quantity: object) -> None:
    with pytest.raises(ValidationError):
        OrderLineInput.model_validate(
            {
                "product_id": "widget",
                "product_name": "Widget",
                "manufacturer_id": "acme",
                "manufacturer_name": "Acme",
                "quantity": quantity,
                "unit_price": "1.00",
                "currency": "USD",
            }
        )


def test_order_input_defaults_to_empty_draft_lines() -> None:
    order = OrderInput(order_id="order-1")

    assert order.lines == []


def test_order_input_validates_every_nested_line() -> None:
    with pytest.raises(ValidationError):
        OrderInput.model_validate(
            {
                "order_id": "order-1",
                "lines": [
                    {
                        "product_id": "widget",
                        "product_name": "Widget",
                        "manufacturer_id": "acme",
                        "manufacturer_name": "Acme",
                        "quantity": 0,
                        "unit_price": "1.00",
                        "currency": "USD",
                    }
                ],
            }
        )
