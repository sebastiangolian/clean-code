from decimal import Decimal
from typing import Any, cast

import pytest
from pydantic import ValidationError

from domain import Manufacturer, Product

ACME = Manufacturer(manufacturer_id="acme", name="Acme Ltd.")


def make_product(**changes: object) -> Product:
    data = {
        "product_id": "widget",
        "name": "Widget",
        "manufacturer": ACME,
        "unit_price": Decimal("12.50"),
        "currency": "USD",
    }
    return Product.model_validate(data | changes)


def test_product_normalizes_text_and_currency() -> None:
    product = make_product(product_id=" widget ", currency=" pln ")

    assert product.product_id == "widget"
    assert product.currency == "PLN"


@pytest.mark.parametrize(
    "changes",
    [
        {"product_id": " "},
        {"name": ""},
        {"unit_price": Decimal("-0.01")},
        {"unit_price": Decimal("NaN")},
        {"unit_price": 12.5},
        {"currency": "US"},
        {"currency": "U$D"},
        {"manufacturer": "acme"},
        {"unexpected": True},
    ],
)
def test_product_rejects_invalid_data(changes: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        make_product(**changes)


def test_product_is_immutable() -> None:
    with pytest.raises(ValidationError):
        cast(Any, make_product()).name = "Changed"
