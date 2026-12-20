from decimal import Decimal
from typing import Protocol

from attrs import Attribute, field, frozen

from domain.ordering.aggregates import Order
from domain.ordering.specifications import HasMinimumSubtotal
from domain.shared import BusinessRuleError, Money, Specification


class DiscountRule(Protocol):
    def discount_for(self, order: Order) -> Money | None: ...


def _percent_in_range(
    _instance: object, _attribute: Attribute[Decimal], percent: Decimal
) -> None:
    if not Decimal("0") < percent <= Decimal("100"):
        raise BusinessRuleError(
            f"a discount must be between 0 and 100 percent, got {percent}"
        )


@frozen
class PercentageDiscount(DiscountRule):
    percent: Decimal = field(validator=_percent_in_range)
    applies_to: Specification[Order]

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
