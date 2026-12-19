from dataclasses import dataclass, replace

from domain.catalog import Manufacturer, Product
from domain.shared import Money
from domain.shared.validation import require_positive_quantity, require_text


@dataclass(frozen=True, slots=True)
class OrderItem:
    product_id: str
    product_name: str
    manufacturer: Manufacturer
    quantity: int
    unit_price: Money

    def __post_init__(self) -> None:
        require_text(self.product_id, "product id")
        require_text(self.product_name, "product name")
        require_positive_quantity(self.quantity)

    @classmethod
    def from_product(cls, product: Product, quantity: int = 1) -> OrderItem:
        return cls(
            product_id=product.id,
            product_name=product.name,
            manufacturer=product.manufacturer,
            quantity=quantity,
            unit_price=product.price,
        )

    def with_added_quantity(self, quantity: int) -> OrderItem:
        return replace(self, quantity=self.quantity + quantity)

    def has_same_product_snapshot(self, other: OrderItem) -> bool:
        return self._snapshot() == other._snapshot()

    @property
    def total(self) -> Money:
        return self.unit_price * self.quantity

    def _snapshot(self) -> tuple[object, ...]:
        return (self.product_id, self.product_name, self.manufacturer, self.unit_price)
