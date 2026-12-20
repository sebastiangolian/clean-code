from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from domain.shared.errors import BusinessRuleError
from domain.shared.validation import require_amount, require_currency_code

_CENT = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        require_amount(self.amount)
        require_currency_code(self.currency)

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
