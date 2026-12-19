from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field, StrictInt, StrictStr, TypeAdapter

from clean_code.base import DomainModel
from clean_code.domain.product import Product, require_decimal

NonEmptyText = Annotated[StrictStr, Field(min_length=1)]
PositiveQuantity = Annotated[StrictInt, Field(gt=0)]
NonNegativeAmount = Annotated[
    Decimal,
    BeforeValidator(require_decimal),
    Field(ge=Decimal("0"), allow_inf_nan=False),
]
NormalizedCurrency = Annotated[StrictStr, Field(pattern=r"^[A-Z]{3}$")]

_quantity_adapter = TypeAdapter(PositiveQuantity)


class OrderLine(DomainModel):
    product_id: NonEmptyText
    product_name: NonEmptyText
    manufacturer_id: NonEmptyText
    manufacturer_name: NonEmptyText
    quantity: PositiveQuantity
    unit_price: NonNegativeAmount
    currency: NormalizedCurrency

    @classmethod
    def from_product(cls, product: Product, quantity: int = 1) -> OrderLine:
        if not isinstance(product, Product):
            raise TypeError("product must be a Product")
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
