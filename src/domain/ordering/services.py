from collections.abc import Iterable
from typing import Protocol

from domain.ordering.aggregates import Order
from domain.ordering.policies import DiscountRule
from domain.ordering.value_objects import PriceBreakdown
from domain.shared import BusinessRuleError, Money


class OrderPricing(Protocol):
    def price(self, order: Order) -> PriceBreakdown: ...


class PricingService(OrderPricing):
    def __init__(self, discounts: Iterable[DiscountRule] = ()) -> None:
        self._discounts = tuple(discounts)

    def price(self, order: Order) -> PriceBreakdown:
        subtotal = order.subtotal
        if subtotal is None:
            raise BusinessRuleError("an empty order has no price")
        return PriceBreakdown(
            subtotal=subtotal, discount=self._total_discount(order, subtotal)
        )

    def _total_discount(self, order: Order, subtotal: Money) -> Money:
        discounts = (rule.discount_for(order) for rule in self._discounts)
        total = sum(
            (discount for discount in discounts if discount is not None),
            start=Money.zero(subtotal.currency),
        )
        return subtotal if total.amount > subtotal.amount else total
