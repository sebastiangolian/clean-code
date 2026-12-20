from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from domain.ordering.aggregates import Order
from domain.ordering.specifications import HasMinimumSubtotal
from domain.shared import BusinessRuleError, Money, Specification


class DiscountRule(Protocol):
    def discount_for(self, order: Order) -> Money | None: ...


@dataclass(frozen=True, slots=True)
class PercentageDiscount(DiscountRule):
    percent: Decimal
    applies_to: Specification[Order]

    def __post_init__(self) -> None:
        if not Decimal("0") < self.percent <= Decimal("100"):
            raise BusinessRuleError(
                f"a discount must be between 0 and 100 percent, got {self.percent}"
            )

    def discount_for(self, order: Order) -> Money | None:
        subtotal = order.subtotal
        if subtotal is None or not self.applies_to.is_satisfied_by(order):
            return None
        return subtotal.percentage(self.percent)


DEFAULT_DISCOUNTS: tuple[DiscountRule, ...] = (
    PercentageDiscount(
        percent=Decimal("10"),
        applies_to=HasMinimumSubtotal(Money(amount=Decimal("100"), currency="USD")),
    ),
)
