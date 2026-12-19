from decimal import Decimal

import pytest
from pydantic import ValidationError

from domain.shared import BusinessRuleError, Money


def usd(amount: str) -> Money:
    return Money(amount=Decimal(amount), currency="USD")


def test_money_normalizes_currency() -> None:
    assert Money(amount=Decimal("1"), currency=" usd ").currency == "USD"


def test_money_adds_amounts_in_the_same_currency() -> None:
    assert usd("2.50") + usd("1.25") == usd("3.75")


def test_money_rejects_adding_different_currencies() -> None:
    euros = Money(amount=Decimal("1"), currency="EUR")

    with pytest.raises(BusinessRuleError, match="cannot add EUR"):
        _ = usd("1") + euros


def test_money_multiplies_by_quantity() -> None:
    assert usd("2.50") * 3 == usd("7.50")


@pytest.mark.parametrize(
    ("amount", "currency"),
    [
        (Decimal("-0.01"), "USD"),
        (Decimal("NaN"), "USD"),
        (12.5, "USD"),
        (Decimal("1"), "US"),
        (Decimal("1"), "U$D"),
    ],
)
def test_money_rejects_invalid_values(amount: object, currency: str) -> None:
    with pytest.raises(ValidationError):
        Money.model_validate({"amount": amount, "currency": currency})
