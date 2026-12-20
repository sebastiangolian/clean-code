from collections.abc import Callable
from typing import Any, cast

import pytest
from attrs import evolve
from attrs.exceptions import FrozenInstanceError

from domain.catalog import Product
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
        evolve(make_product(), **changes)


def test_product_is_immutable(make_product: ProductFactory) -> None:
    with pytest.raises(FrozenInstanceError):
        cast(Any, make_product()).name = "Changed"


def test_new_product_has_no_events(make_product: ProductFactory) -> None:
    assert make_product().pull_events() == ()
