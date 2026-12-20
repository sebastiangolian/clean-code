from dataclasses import dataclass

from domain.ordering.aggregates import Order
from domain.shared import Money, Specification


@dataclass(frozen=True, slots=True)
class MinimumSubtotal(Specification[Order]):
    threshold: Money

    def is_satisfied_by(self, candidate: Order) -> bool:
        subtotal = candidate.subtotal
        return (
            subtotal is not None
            and subtotal.currency == self.threshold.currency
            and subtotal.amount >= self.threshold.amount
        )


@dataclass(frozen=True, slots=True)
class ContainsManufacturer(Specification[Order]):
    manufacturer_id: str

    def is_satisfied_by(self, candidate: Order) -> bool:
        return any(
            item.product.manufacturer_id == self.manufacturer_id
            for item in candidate.items
        )
