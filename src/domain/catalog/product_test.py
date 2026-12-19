from collections.abc import Callable
from dataclasses import FrozenInstanceError, replace
from typing import Any, cast

import pytest

from domain.catalog import Manufacturer, Product
from domain.shared import BusinessRuleError

ProductFactory = Callable[..., Product]


@pytest.mark.parametrize(
    "changes",
    [{"id": ""}, {"id": " widget "}, {"name": " "}],
)
def test_product_rejects_invalid_text(
    make_product: ProductFactory, changes: dict[str, Any]
) -> None:
    with pytest.raises(BusinessRuleError):
        replace(make_product(), **changes)


@pytest.mark.parametrize(("manufacturer_id", "name"), [("", "Acme"), ("acme", " ")])
def test_manufacturer_rejects_invalid_text(manufacturer_id: str, name: str) -> None:
    with pytest.raises(BusinessRuleError):
        Manufacturer(id=manufacturer_id, name=name)


def test_manufacturer_is_compared_by_value() -> None:
    assert Manufacturer(id="acme", name="Acme") == Manufacturer(id="acme", name="Acme")
    assert Manufacturer(id="acme", name="Acme") != Manufacturer(id="acme", name="ACME")


def test_product_is_immutable(make_product: ProductFactory) -> None:
    with pytest.raises(FrozenInstanceError):
        cast(Any, make_product()).name = "Changed"
