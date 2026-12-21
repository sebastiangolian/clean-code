from collections.abc import Callable
from decimal import Decimal
from typing import Any, cast

import pytest

from domain.shared import Address, BusinessRuleError, Money

MoneyFactory = Callable[[str], Money]


def test_money_adds_amounts_in_the_same_currency(usd: MoneyFactory) -> None:
    assert usd("2.50") + usd("1.25") == usd("3.75")


def test_money_rejects_adding_different_currencies(usd: MoneyFactory) -> None:
    euros = Money(amount=Decimal("1"), currency="EUR")

    with pytest.raises(BusinessRuleError, match="cannot combine EUR"):
        _ = usd("1") + euros


def test_money_multiplies_by_quantity(usd: MoneyFactory) -> None:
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


@pytest.mark.parametrize("amount", ["2.555", "0.001"])
def test_money_rejects_fractions_of_a_cent(amount: str) -> None:
    with pytest.raises(BusinessRuleError, match="two decimal places"):
        Money(amount=Decimal(amount), currency="USD")


def test_money_accepts_trailing_zeros_beyond_cents(usd: MoneyFactory) -> None:
    assert usd("2.500") == usd("2.50")


def test_money_subtracts_amounts_in_the_same_currency(usd: MoneyFactory) -> None:
    assert usd("2.50") - usd("1.25") == usd("1.25")


def test_money_cannot_become_negative(usd: MoneyFactory) -> None:
    with pytest.raises(BusinessRuleError, match="non-negative"):
        _ = usd("1") - usd("2")


@pytest.mark.parametrize(
    ("amount", "percent", "expected"),
    [("100", "10", "10.00"), ("0.05", "50", "0.03"), ("19.99", "0", "0.00")],
)
def test_money_percentage_rounds_to_cents(
    usd: MoneyFactory, amount: str, percent: str, expected: str
) -> None:
    assert usd(amount).percentage(Decimal(percent)) == usd(expected)


def test_money_zero_has_amount_zero(usd: MoneyFactory) -> None:
    assert Money.zero("USD") == usd("0")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"street": ""}, "street"),
        ({"city": " Springfield"}, "city"),
        ({"postal_code": ""}, "postal code"),
        ({"country": "us"}, "country"),
        ({"country": "USA"}, "country"),
    ],
)
def test_address_rejects_invalid_parts(changes: dict[str, str], message: str) -> None:
    parts = {
        "street": "Main Street 1",
        "city": "Springfield",
        "postal_code": "12345",
        "country": "US",
    }

    with pytest.raises(BusinessRuleError, match=message):
        Address(**(parts | changes))
