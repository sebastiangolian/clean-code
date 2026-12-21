from collections.abc import Callable
from decimal import Decimal
from typing import Any

import pytest
from attrs import evolve

from domain.ordering import OrderItem, PriceBreakdown, ProductSnapshot
from domain.shared import BusinessRuleError, Money

SnapshotFactory = Callable[..., ProductSnapshot]
MoneyFactory = Callable[[str], Money]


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


def test_order_item_records_missing_quantity(make_snapshot: SnapshotFactory) -> None:
    item = OrderItem(product=make_snapshot(), quantity=3)

    assert item.missing_quantity == 0
    assert item.with_missing_quantity(2).missing_quantity == 2


@pytest.mark.parametrize("missing_quantity", [-1, 4])
def test_order_item_rejects_missing_quantity_outside_ordered(
    make_snapshot: SnapshotFactory, missing_quantity: int
) -> None:
    with pytest.raises(BusinessRuleError, match="missing quantity"):
        OrderItem(
            product=make_snapshot(), quantity=3, missing_quantity=missing_quantity
        )


@pytest.mark.parametrize(
    "changes", [{"id": ""}, {"name": " "}, {"manufacturer_name": " acme "}]
)
def test_product_snapshot_rejects_invalid_text(
    make_snapshot: SnapshotFactory, changes: dict[str, Any]
) -> None:
    with pytest.raises(BusinessRuleError):
        evolve(make_snapshot(), **changes)


def test_price_breakdown_total_is_subtotal_minus_discount(usd: MoneyFactory) -> None:
    price = PriceBreakdown(subtotal=usd("10.00"), discount=usd("2.50"))

    assert price.total == usd("7.50")


@pytest.mark.parametrize(
    ("discount", "message"),
    [
        (Money(amount=Decimal("1"), currency="EUR"), "subtotal's currency"),
        (Money(amount=Decimal("10.01"), currency="USD"), "cannot exceed"),
    ],
)
def test_price_breakdown_rejects_invalid_discount(
    usd: MoneyFactory, discount: Money, message: str
) -> None:
    with pytest.raises(BusinessRuleError, match=message):
        PriceBreakdown(subtotal=usd("10.00"), discount=discount)
