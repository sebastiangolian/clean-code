from collections.abc import Callable

import pytest

from domain.ordering import (
    ContainsProductsOf,
    HasMinimumSubtotal,
    Order,
    ProductSnapshot,
)
from domain.shared import BusinessRuleError, Money

SnapshotFactory = Callable[..., ProductSnapshot]
MoneyFactory = Callable[[str], Money]
OrderFactory = Callable[..., Order]


@pytest.mark.parametrize(
    ("price", "currency", "expected"),
    [("99.99", "USD", False), ("100", "USD", True), ("500", "EUR", False)],
)
def test_has_minimum_subtotal_compares_amounts_in_the_same_currency(
    make_snapshot: SnapshotFactory,
    make_order: OrderFactory,
    usd: MoneyFactory,
    price: str,
    currency: str,
    expected: bool,
) -> None:
    spec = HasMinimumSubtotal(usd("100"))
    order = make_order(make_snapshot(price=price, currency=currency))

    assert spec.is_satisfied_by(order) is expected


def test_has_minimum_subtotal_is_not_met_by_empty_order(usd: MoneyFactory) -> None:
    assert not HasMinimumSubtotal(usd("0")).is_satisfied_by(
        Order("order-1", "customer-1")
    )


def test_contains_products_of_manufacturer(
    make_snapshot: SnapshotFactory, make_order: OrderFactory
) -> None:
    order = make_order(make_snapshot())

    assert ContainsProductsOf("acme").is_satisfied_by(order)
    assert not ContainsProductsOf("other").is_satisfied_by(order)


@pytest.mark.parametrize("manufacturer_id", ["", " acme "])
def test_contains_products_of_rejects_invalid_manufacturer_id(
    manufacturer_id: str,
) -> None:
    with pytest.raises(BusinessRuleError, match="manufacturer id"):
        ContainsProductsOf(manufacturer_id)
