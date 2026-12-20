from collections.abc import Callable
from decimal import Decimal

import pytest

from domain.ordering import (
    ContainsManufacturer,
    MinimumSubtotal,
    Order,
    PercentageDiscount,
    ProductSnapshot,
)
from domain.shared import BusinessRuleError, Money

SnapshotFactory = Callable[..., ProductSnapshot]


def usd(amount: str) -> Money:
    return Money(amount=Decimal(amount), currency="USD")


def order_with(snapshot: ProductSnapshot, quantity: int) -> Order:
    order = Order("order-1")
    order.add_item(snapshot, quantity)
    return order


def test_discount_is_a_percentage_of_the_subtotal(
    make_snapshot: SnapshotFactory,
) -> None:
    rule = PercentageDiscount(
        percent=Decimal("15"), applies_to=MinimumSubtotal(usd("0"))
    )

    assert rule.discount_for(order_with(make_snapshot(price="20.00"), 1)) == usd("3.00")


def test_empty_order_gets_no_discount() -> None:
    rule = PercentageDiscount(
        percent=Decimal("15"), applies_to=MinimumSubtotal(usd("0"))
    )

    assert rule.discount_for(Order("order-1")) is None


def test_discount_rule_combines_specifications(make_snapshot: SnapshotFactory) -> None:
    rule = PercentageDiscount(
        percent=Decimal("50"),
        applies_to=MinimumSubtotal(usd("10")) & ~ContainsManufacturer("acme"),
    )
    acme_order = order_with(make_snapshot(price="20.00"), 1)

    assert rule.discount_for(acme_order) is None


@pytest.mark.parametrize("percent", ["0", "-5", "100.01"])
def test_discount_percent_must_be_within_range(percent: str) -> None:
    with pytest.raises(BusinessRuleError, match="between 0 and 100"):
        PercentageDiscount(
            percent=Decimal(percent), applies_to=MinimumSubtotal(usd("0"))
        )
