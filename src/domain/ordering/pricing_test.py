from collections.abc import Callable
from decimal import Decimal

import pytest

from domain.ordering import (
    ContainsManufacturer,
    MinimumSubtotal,
    Order,
    PercentageDiscount,
    PriceBreakdown,
    PricingService,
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


def ten_percent_from(threshold: str) -> PercentageDiscount:
    return PercentageDiscount(
        percent=Decimal("10"), applies_to=MinimumSubtotal(usd(threshold))
    )


def test_empty_order_has_no_price() -> None:
    assert PricingService().price(Order("order-1")) is None


def test_price_without_discounts(make_snapshot: SnapshotFactory) -> None:
    price = PricingService().price(order_with(make_snapshot(price="25.00"), 2))

    assert price == PriceBreakdown(
        subtotal=usd("50.00"), discount=usd("0"), total=usd("50.00")
    )


@pytest.mark.parametrize(
    ("quantity", "expected_discount"), [(3, "0"), (4, "10.00"), (5, "12.50")]
)
def test_discount_applies_only_when_specification_is_met(
    make_snapshot: SnapshotFactory, quantity: int, expected_discount: str
) -> None:
    pricing = PricingService([ten_percent_from("100")])

    price = pricing.price(order_with(make_snapshot(price="25.00"), quantity))

    assert price is not None
    assert price.discount == usd(expected_discount)
    assert price.total == price.subtotal - price.discount


def test_discounts_add_up_but_never_exceed_subtotal(
    make_snapshot: SnapshotFactory,
) -> None:
    everything = MinimumSubtotal(usd("0"))
    pricing = PricingService(
        [
            PercentageDiscount(percent=Decimal("60"), applies_to=everything),
            PercentageDiscount(percent=Decimal("60"), applies_to=everything),
        ]
    )

    price = pricing.price(order_with(make_snapshot(price="10.00"), 1))

    assert price == PriceBreakdown(
        subtotal=usd("10.00"), discount=usd("10.00"), total=usd("0")
    )


def test_discount_rule_combines_specifications(make_snapshot: SnapshotFactory) -> None:
    rule = PercentageDiscount(
        percent=Decimal("50"),
        applies_to=MinimumSubtotal(usd("10")) & ~ContainsManufacturer("acme"),
    )
    acme_order = order_with(make_snapshot(price="20.00"), 1)

    assert rule.discount_for(acme_order) is None


def test_minimum_subtotal_ignores_other_currencies(
    make_snapshot: SnapshotFactory,
) -> None:
    euro_order = order_with(make_snapshot(price="500", currency="EUR"), 1)

    assert not MinimumSubtotal(usd("100")).is_satisfied_by(euro_order)


@pytest.mark.parametrize("percent", ["0", "-5", "100.01"])
def test_discount_percent_must_be_within_range(percent: str) -> None:
    with pytest.raises(BusinessRuleError, match="between 0 and 100"):
        PercentageDiscount(
            percent=Decimal(percent), applies_to=MinimumSubtotal(usd("0"))
        )
