from base import StrictModel
from domain.catalog import Manufacturer, Product
from domain.shared import Money
from domain.shared.types import NonEmptyText, PositiveQuantity


class OrderItem(StrictModel):
    product_id: NonEmptyText
    product_name: NonEmptyText
    manufacturer: Manufacturer
    quantity: PositiveQuantity
    unit_price: Money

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
        return self.model_validate(
            self.model_dump() | {"quantity": self.quantity + quantity}
        )

    def has_same_product_snapshot(self, other: OrderItem) -> bool:
        ignored = {"quantity"}
        return self.model_dump(exclude=ignored) == other.model_dump(exclude=ignored)

    @property
    def total(self) -> Money:
        return self.unit_price * self.quantity
