from collections.abc import Callable
from decimal import Decimal
from typing import Any, cast

import pytest
from pydantic import ValidationError

from domain import Product

ProductFactory = Callable[..., Product]


def test_product_normalizes_text_and_currency(make_product: ProductFactory) -> None:
    data = make_product().model_dump() | {"product_id": " widget ", "currency": " pln "}

    product = Product.model_validate(data)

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
def test_product_rejects_invalid_data(
    make_product: ProductFactory, changes: dict[str, object]
) -> None:
    with pytest.raises(ValidationError):
        Product.model_validate(make_product().model_dump() | changes)


def test_product_is_immutable(make_product: ProductFactory) -> None:
    with pytest.raises(ValidationError):
        cast(Any, make_product()).name = "Changed"
