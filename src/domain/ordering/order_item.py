from dataclasses import dataclass, replace

from domain.ordering.product_snapshot import ProductSnapshot
from domain.shared import Money
from domain.shared.validation import require_positive_quantity


@dataclass(frozen=True, slots=True)
class OrderItem:
    product: ProductSnapshot
    quantity: int

    def __post_init__(self) -> None:
        require_positive_quantity(self.quantity)

    def with_added_quantity(self, quantity: int) -> OrderItem:
        return replace(self, quantity=self.quantity + quantity)

    @property
    def total(self) -> Money:
        return self.product.unit_price * self.quantity
