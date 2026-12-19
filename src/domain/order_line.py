from decimal import Decimal

from base import DomainModel
from domain.product import Product
from domain.types import CurrencyCode, NonEmptyText, NonNegativeAmount, PositiveQuantity


class OrderLine(DomainModel):
    product_id: NonEmptyText
    product_name: NonEmptyText
    manufacturer_id: NonEmptyText
    manufacturer_name: NonEmptyText
    quantity: PositiveQuantity
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    @classmethod
    def from_product(cls, product: Product, quantity: int = 1) -> OrderLine:
        return cls(
            product_id=product.product_id,
            product_name=product.name,
            manufacturer_id=product.manufacturer.manufacturer_id,
            manufacturer_name=product.manufacturer.name,
            quantity=quantity,
            unit_price=product.unit_price,
            currency=product.currency,
        )

    def with_added_quantity(self, quantity: int) -> OrderLine:
        return self.model_validate(
            self.model_dump() | {"quantity": self.quantity + quantity}
        )

    def has_same_product_snapshot(self, other: OrderLine) -> bool:
        snapshot = {"quantity"}
        return self.model_dump(exclude=snapshot) == other.model_dump(exclude=snapshot)

    @property
    def total(self) -> Decimal:
        return self.unit_price * self.quantity
