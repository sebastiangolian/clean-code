from collections.abc import Callable
from decimal import Decimal

import pytest

from domain.ordering import (
    ContainsManufacturer,
    MinimumSubtotal,
    Order,
    ProductSnapshot,
)
from domain.shared import Money


def order_of(snapshot: ProductSnapshot, quantity: int = 1) -> Order:
    order = Order("order-1")
    order.add_item(snapshot, quantity)
    return order


@pytest.mark.parametrize(
    ("price", "currency", "expected"),
    [("99.99", "USD", False), ("100", "USD", True), ("500", "EUR", False)],
)
def test_minimum_subtotal_compares_amounts_in_the_same_currency(
    make_snapshot: Callable[..., ProductSnapshot],
    price: str,
    currency: str,
    expected: bool,
) -> None:
    spec = MinimumSubtotal(Money(amount=Decimal("100"), currency="USD"))

    assert (
        spec.is_satisfied_by(order_of(make_snapshot(price=price, currency=currency)))
        is expected
    )


def test_minimum_subtotal_is_not_met_by_empty_order() -> None:
    spec = MinimumSubtotal(Money(amount=Decimal("0"), currency="USD"))

    assert not spec.is_satisfied_by(Order("order-1"))


def test_contains_manufacturer(make_snapshot: Callable[..., ProductSnapshot]) -> None:
    order = order_of(make_snapshot())

    assert ContainsManufacturer("acme").is_satisfied_by(order)
    assert not ContainsManufacturer("other").is_satisfied_by(order)
