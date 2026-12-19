from dataclasses import dataclass
from decimal import Decimal

from domain.shared.errors import BusinessRuleError
from domain.shared.validation import require_amount, require_currency_code


@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        require_amount(self.amount)
        require_currency_code(self.currency)

    def __add__(self, other: Money) -> Money:
        if other.currency != self.currency:
            raise BusinessRuleError(
                f"cannot add {other.currency} to an amount in {self.currency}"
            )
        return Money(amount=self.amount + other.amount, currency=self.currency)

    def __mul__(self, quantity: int) -> Money:
        return Money(amount=self.amount * quantity, currency=self.currency)
