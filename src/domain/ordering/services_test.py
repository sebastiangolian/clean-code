from collections.abc import Callable
from decimal import Decimal

import pytest

from domain.ordering import (
    HasMinimumSubtotal,
    Order,
    PercentageDiscount,
    PriceBreakdown,
    PricingService,
    ProductSnapshot,
)
from domain.shared import BusinessRuleError, Money

SnapshotFactory = Callable[..., ProductSnapshot]
MoneyFactory = Callable[[str], Money]
OrderFactory = Callable[..., Order]


def test_empty_order_has_no_price() -> None:
    with pytest.raises(BusinessRuleError, match="empty order"):
        PricingService().price(Order("order-1", "customer-1"))


def test_price_without_discounts(
    make_snapshot: SnapshotFactory, make_order: OrderFactory, usd: MoneyFactory
) -> None:
    price = PricingService().price(make_order(make_snapshot(price="25.00"), 2))

    assert price == PriceBreakdown(subtotal=usd("50.00"), discount=usd("0"))
    assert price.total == usd("50.00")


@pytest.mark.parametrize(
    ("quantity", "expected_discount"), [(3, "0"), (4, "10.00"), (5, "12.50")]
)
def test_discount_applies_only_when_specification_is_met(
    make_snapshot: SnapshotFactory,
    make_order: OrderFactory,
    usd: MoneyFactory,
    quantity: int,
    expected_discount: str,
) -> None:
    ten_percent = PercentageDiscount(
        percent=Decimal("10"), applies_to=HasMinimumSubtotal(usd("100"))
    )

    price = PricingService([ten_percent]).price(
        make_order(make_snapshot(price="25.00"), quantity)
    )

    assert price.discount == usd(expected_discount)


def test_discounts_add_up_but_never_exceed_subtotal(
    make_snapshot: SnapshotFactory, make_order: OrderFactory, usd: MoneyFactory
) -> None:
    everything = HasMinimumSubtotal(usd("0"))
    pricing = PricingService(
        [
            PercentageDiscount(percent=Decimal("60"), applies_to=everything),
            PercentageDiscount(percent=Decimal("60"), applies_to=everything),
        ]
    )

    price = pricing.price(make_order(make_snapshot(price="10.00")))

    assert price == PriceBreakdown(subtotal=usd("10.00"), discount=usd("10.00"))
    assert price.total == usd("0")
