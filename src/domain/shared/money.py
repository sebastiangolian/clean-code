from base import StrictModel
from domain.shared.errors import BusinessRuleError
from domain.shared.types import CurrencyCode, NonNegativeAmount


class Money(StrictModel):
    amount: NonNegativeAmount
    currency: CurrencyCode

    def __add__(self, other: Money) -> Money:
        if other.currency != self.currency:
            raise BusinessRuleError(
                f"cannot add {other.currency} to an amount in {self.currency}"
            )
        return Money(amount=self.amount + other.amount, currency=self.currency)

    def __mul__(self, quantity: int) -> Money:
        return Money(amount=self.amount * quantity, currency=self.currency)
