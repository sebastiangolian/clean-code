from decimal import ROUND_HALF_UP, Decimal

from attrs import field, frozen

from domain.shared.errors import BusinessRuleError
from domain.shared.validation import (
    country_code,
    currency_code,
    money_amount,
    non_empty_text,
)

_CENT = Decimal("0.01")


@frozen
class Money:
    amount: Decimal = field(validator=money_amount)
    currency: str = field(validator=currency_code)

    @classmethod
    def zero(cls, currency: str) -> Money:
        return cls(amount=Decimal("0.00"), currency=currency)

    def __add__(self, other: Money) -> Money:
        self._ensure_same_currency(other)
        return Money(amount=self.amount + other.amount, currency=self.currency)

    def __sub__(self, other: Money) -> Money:
        self._ensure_same_currency(other)
        return Money(amount=self.amount - other.amount, currency=self.currency)

    def __mul__(self, quantity: int) -> Money:
        return Money(amount=self.amount * quantity, currency=self.currency)

    def percentage(self, percent: Decimal) -> Money:
        amount = (self.amount * percent / 100).quantize(_CENT, rounding=ROUND_HALF_UP)
        return Money(amount=amount, currency=self.currency)

    def _ensure_same_currency(self, other: Money) -> None:
        if other.currency != self.currency:
            raise BusinessRuleError(
                f"cannot combine {other.currency} with an amount in {self.currency}"
            )


@frozen
class Address:
    street: str = field(validator=non_empty_text("street"))
    city: str = field(validator=non_empty_text("city"))
    postal_code: str = field(validator=non_empty_text("postal code"))
    country: str = field(validator=country_code)
