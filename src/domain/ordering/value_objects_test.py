from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal
from typing import Any

import pytest

from domain.ordering import OrderItem, ProductSnapshot
from domain.shared import BusinessRuleError, Money

SnapshotFactory = Callable[..., ProductSnapshot]


def test_order_item_total_and_added_quantity(make_snapshot: SnapshotFactory) -> None:
    item = OrderItem(product=make_snapshot(price="2.50"), quantity=2)

    assert item.total == Money(amount=Decimal("5.00"), currency="USD")
    assert item.with_added_quantity(3).quantity == 5


@pytest.mark.parametrize("quantity", [0, -1, True])
def test_order_item_rejects_invalid_quantity(
    make_snapshot: SnapshotFactory, quantity: int
) -> None:
    with pytest.raises(BusinessRuleError, match="quantity"):
        OrderItem(product=make_snapshot(), quantity=quantity)


@pytest.mark.parametrize(
    "changes", [{"id": ""}, {"name": " "}, {"manufacturer_name": " acme "}]
)
def test_product_snapshot_rejects_invalid_text(
    make_snapshot: SnapshotFactory, changes: dict[str, Any]
) -> None:
    with pytest.raises(BusinessRuleError):
        replace(make_snapshot(), **changes)
