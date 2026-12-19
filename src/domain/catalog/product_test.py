from collections.abc import Callable
from typing import Any, cast

import pytest
from pydantic import ValidationError

from domain.catalog import Product

ProductFactory = Callable[..., Product]


def test_product_normalizes_text(make_product: ProductFactory) -> None:
    data = make_product().model_dump() | {"id": " widget "}

    assert Product.model_validate(data).id == "widget"


@pytest.mark.parametrize(
    "changes",
    [
        {"id": " "},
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
