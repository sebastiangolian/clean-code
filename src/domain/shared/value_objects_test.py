from decimal import Decimal
from typing import Any, cast

import pytest

from domain.shared import BusinessRuleError, Money


def usd(amount: str) -> Money:
    return Money(amount=Decimal(amount), currency="USD")


def test_money_adds_amounts_in_the_same_currency() -> None:
    assert usd("2.50") + usd("1.25") == usd("3.75")


def test_money_rejects_adding_different_currencies() -> None:
    euros = Money(amount=Decimal("1"), currency="EUR")

    with pytest.raises(BusinessRuleError, match="cannot combine EUR"):
        _ = usd("1") + euros


def test_money_multiplies_by_quantity() -> None:
    assert usd("2.50") * 3 == usd("7.50")


@pytest.mark.parametrize(
    ("amount", "currency"),
    [
        (Decimal("-0.01"), "USD"),
        (Decimal("NaN"), "USD"),
        (Decimal("Infinity"), "USD"),
        (cast(Any, 12.5), "USD"),
        (Decimal("1"), "US"),
        (Decimal("1"), "usd"),
    ],
)
def test_money_rejects_invalid_values(amount: Decimal, currency: str) -> None:
    with pytest.raises(BusinessRuleError):
        Money(amount=amount, currency=currency)


def test_money_subtracts_amounts_in_the_same_currency() -> None:
    assert usd("2.50") - usd("1.25") == usd("1.25")


def test_money_cannot_become_negative() -> None:
    with pytest.raises(BusinessRuleError, match="non-negative"):
        _ = usd("1") - usd("2")


@pytest.mark.parametrize(
    ("amount", "percent", "expected"),
    [("100", "10", "10.00"), ("0.05", "50", "0.03"), ("19.99", "0", "0.00")],
)
def test_money_percentage_rounds_to_cents(
    amount: str, percent: str, expected: str
) -> None:
    assert usd(amount).percentage(Decimal(percent)) == usd(expected)


def test_money_zero() -> None:
    assert Money.zero("USD") == usd("0")
