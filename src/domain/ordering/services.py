from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from domain.ordering.aggregates import Order
from domain.ordering.value_objects import PriceBreakdown
from domain.shared import BusinessRuleError, Money, Specification


class OrderPricing(Protocol):
    def price(self, order: Order) -> PriceBreakdown | None: ...


class DiscountRule(Protocol):
    def discount_for(self, order: Order) -> Money | None: ...


@dataclass(frozen=True, slots=True)
class PercentageDiscount:
    percent: Decimal
    applies_to: Specification[Order]

    def __post_init__(self) -> None:
        if not Decimal("0") < self.percent <= Decimal("100"):
            raise BusinessRuleError(
                f"a discount must be between 0 and 100 percent, got {self.percent}"
            )

    def discount_for(self, order: Order) -> Money | None:
        subtotal = order.total
        if subtotal is None or not self.applies_to.is_satisfied_by(order):
            return None
        return subtotal.percentage(self.percent)


class PricingService:
    def __init__(self, discounts: Iterable[DiscountRule] = ()) -> None:
        self._discounts = tuple(discounts)

    def price(self, order: Order) -> PriceBreakdown | None:
        subtotal = order.total
        if subtotal is None:
            return None
        discount = self._total_discount(order, subtotal)
        return PriceBreakdown(
            subtotal=subtotal, discount=discount, total=subtotal - discount
        )

    def _total_discount(self, order: Order, subtotal: Money) -> Money:
        discounts = (rule.discount_for(order) for rule in self._discounts)
        total = sum(
            (discount for discount in discounts if discount is not None),
            start=Money.zero(subtotal.currency),
        )
        return subtotal if total.amount > subtotal.amount else total
