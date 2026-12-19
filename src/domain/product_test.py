from collections.abc import Callable
from typing import Any, cast

import pytest
from pydantic import ValidationError

from domain import Product

ProductFactory = Callable[..., Product]


def test_product_normalizes_text(make_product: ProductFactory) -> None:
    data = make_product().model_dump() | {"product_id": " widget "}

    assert Product.model_validate(data).product_id == "widget"


@pytest.mark.parametrize(
    "changes",
    [
        {"product_id": " "},
        {"name": ""},
        {"price": {"amount": "-1", "currency": "USD"}},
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
