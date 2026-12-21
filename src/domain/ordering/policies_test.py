from collections.abc import Callable
from decimal import Decimal

import pytest

from domain.ordering import (
    DEFAULT_DISCOUNTS,
    ContainsProductsOf,
    HasMinimumSubtotal,
    Order,
    PercentageDiscount,
    ProductSnapshot,
)
from domain.shared import BusinessRuleError, Money

SnapshotFactory = Callable[..., ProductSnapshot]
MoneyFactory = Callable[[str], Money]
OrderFactory = Callable[..., Order]


def test_discount_is_a_percentage_of_the_subtotal(
    make_snapshot: SnapshotFactory, make_order: OrderFactory, usd: MoneyFactory
) -> None:
    rule = PercentageDiscount(
        percent=Decimal("15"), applies_to=HasMinimumSubtotal(usd("0"))
    )

    assert rule.discount_for(make_order(make_snapshot(price="20.00"))) == usd("3.00")


def test_empty_order_gets_no_discount(usd: MoneyFactory) -> None:
    rule = PercentageDiscount(
        percent=Decimal("15"), applies_to=HasMinimumSubtotal(usd("0"))
    )

    assert rule.discount_for(Order("order-1", "customer-1")) is None


def test_discount_rule_combines_specifications(
    make_snapshot: SnapshotFactory, make_order: OrderFactory, usd: MoneyFactory
) -> None:
    rule = PercentageDiscount(
        percent=Decimal("50"),
        applies_to=HasMinimumSubtotal(usd("10")) & ~ContainsProductsOf("acme"),
    )
    acme_order = make_order(make_snapshot(price="20.00"))

    assert rule.discount_for(acme_order) is None


@pytest.mark.parametrize("percent", ["0", "-5", "100.01"])
def test_discount_percent_must_be_within_range(usd: MoneyFactory, percent: str) -> None:
    with pytest.raises(BusinessRuleError, match="between 0 and 100"):
        PercentageDiscount(
            percent=Decimal(percent), applies_to=HasMinimumSubtotal(usd("0"))
        )


def test_default_discount_is_ten_percent_from_100_usd(
    make_snapshot: SnapshotFactory, make_order: OrderFactory, usd: MoneyFactory
) -> None:
    (rule,) = DEFAULT_DISCOUNTS

    assert rule.discount_for(make_order(make_snapshot(price="99.99"))) is None
    assert rule.discount_for(make_order(make_snapshot(price="100.00"))) == usd("10.00")
