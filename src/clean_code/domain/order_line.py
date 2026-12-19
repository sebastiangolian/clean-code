from decimal import Decimal

from pydantic import InstanceOf, TypeAdapter

from clean_code.base import DomainModel
from clean_code.domain.product import Product
from clean_code.domain.types import (
    CurrencySnapshot,
    NonEmptyText,
    NonNegativeAmount,
    PositiveQuantity,
)

_product_adapter = TypeAdapter(InstanceOf[Product])
_quantity_adapter = TypeAdapter(PositiveQuantity)


class OrderLine(DomainModel):
    product_id: NonEmptyText
    product_name: NonEmptyText
    manufacturer_id: NonEmptyText
    manufacturer_name: NonEmptyText
    quantity: PositiveQuantity
    unit_price: NonNegativeAmount
    currency: CurrencySnapshot

    @classmethod
    def from_product(cls, product: Product, quantity: int = 1) -> OrderLine:
        validated_product = _product_adapter.validate_python(product)
        return cls(
            product_id=validated_product.product_id,
            product_name=validated_product.name,
            manufacturer_id=validated_product.manufacturer.manufacturer_id,
            manufacturer_name=validated_product.manufacturer.name,
            quantity=quantity,
            unit_price=validated_product.unit_price,
            currency=validated_product.currency,
        )

    def with_added_quantity(self, quantity: int) -> OrderLine:
        validated_quantity = _quantity_adapter.validate_python(quantity)
        return OrderLine(
            product_id=self.product_id,
            product_name=self.product_name,
            manufacturer_id=self.manufacturer_id,
            manufacturer_name=self.manufacturer_name,
            quantity=self.quantity + validated_quantity,
            unit_price=self.unit_price,
            currency=self.currency,
        )

    def has_same_product_snapshot(self, other: OrderLine) -> bool:
        return (
            self.product_id == other.product_id
            and self.product_name == other.product_name
            and self.manufacturer_id == other.manufacturer_id
            and self.manufacturer_name == other.manufacturer_name
            and self.unit_price == other.unit_price
            and self.currency == other.currency
        )

    @property
    def total(self) -> Decimal:
        return self.unit_price * self.quantity
