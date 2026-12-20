from attrs import field, frozen

from domain.ordering.aggregates import Order
from domain.shared import Money, Specification
from domain.shared.validation import non_empty_text


@frozen
class HasMinimumSubtotal(Specification[Order]):
    threshold: Money

    def is_satisfied_by(self, candidate: Order) -> bool:
        subtotal = candidate.subtotal
        return (
            subtotal is not None
            and subtotal.currency == self.threshold.currency
            and subtotal.amount >= self.threshold.amount
        )


@frozen
class ContainsProductsOf(Specification[Order]):
    manufacturer_id: str = field(validator=non_empty_text("manufacturer id"))

    def is_satisfied_by(self, candidate: Order) -> bool:
        return any(
            item.product.manufacturer_id == self.manufacturer_id
            for item in candidate.items
        )
