from dataclasses import dataclass

from domain.ordering.aggregates import Order
from domain.shared import Money, Specification
from domain.shared.validation import require_text


@dataclass(frozen=True, slots=True)
class HasMinimumSubtotal(Specification[Order]):
    threshold: Money

    def is_satisfied_by(self, candidate: Order) -> bool:
        subtotal = candidate.subtotal
        return (
            subtotal is not None
            and subtotal.currency == self.threshold.currency
            and subtotal.amount >= self.threshold.amount
        )


@dataclass(frozen=True, slots=True)
class ContainsProductsOf(Specification[Order]):
    manufacturer_id: str

    def __post_init__(self) -> None:
        require_text(self.manufacturer_id, "manufacturer id")

    def is_satisfied_by(self, candidate: Order) -> bool:
        return any(
            item.product.manufacturer_id == self.manufacturer_id
            for item in candidate.items
        )
