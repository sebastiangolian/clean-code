from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field

from clean_code.base import MutableDomainModel
from clean_code.domain import Manufacturer, Order, OrderLine, Product
from clean_code.domain.types import (
    CurrencyCode,
    NonEmptyText,
    PositiveQuantity,
)

NonEmptyString = NonEmptyText


def reject_binary_float(value: object) -> object:
    if isinstance(value, (float, bool)):
        raise ValueError("amount must be supplied as a decimal or integer value")
    return value


NonNegativeAmount = Annotated[
    Decimal,
    BeforeValidator(reject_binary_float),
    Field(
        ge=Decimal("0"),
        allow_inf_nan=False,
        description="Finite, non-negative monetary amount.",
    ),
]


class ProductInput(MutableDomainModel):
    product_id: NonEmptyString = Field(description="Stable product identifier.")
    name: NonEmptyString = Field(description="Non-empty product name.")
    manufacturer: Manufacturer = Field(
        description="Validated domain manufacturer associated with this product."
    )
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    @classmethod
    def from_domain(cls, product: Product) -> ProductInput:
        return cls(
            product_id=product.product_id,
            name=product.name,
            manufacturer=product.manufacturer,
            unit_price=product.unit_price,
            currency=product.currency,
        )

    def to_domain(self) -> Product:
        return Product(
            product_id=self.product_id,
            name=self.name,
            manufacturer=self.manufacturer,
            unit_price=self.unit_price,
            currency=self.currency,
        )


class OrderLineInput(MutableDomainModel):
    product_id: NonEmptyString
    product_name: NonEmptyString
    manufacturer_id: NonEmptyString
    manufacturer_name: NonEmptyString
    quantity: PositiveQuantity
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    @classmethod
    def from_domain(cls, line: OrderLine) -> OrderLineInput:
        return cls(
            product_id=line.product_id,
            product_name=line.product_name,
            manufacturer_id=line.manufacturer_id,
            manufacturer_name=line.manufacturer_name,
            quantity=line.quantity,
            unit_price=line.unit_price,
            currency=line.currency,
        )

    def to_domain(self) -> OrderLine:
        return OrderLine(
            product_id=self.product_id,
            product_name=self.product_name,
            manufacturer_id=self.manufacturer_id,
            manufacturer_name=self.manufacturer_name,
            quantity=self.quantity,
            unit_price=self.unit_price,
            currency=self.currency,
        )

    def to_product(self) -> Product:
        return Product(
            product_id=self.product_id,
            name=self.product_name,
            manufacturer=Manufacturer(
                manufacturer_id=self.manufacturer_id,
                name=self.manufacturer_name,
            ),
            unit_price=self.unit_price,
            currency=self.currency,
        )


class AddOrderLineInput(MutableDomainModel):
    product_id: NonEmptyString = Field(description="Catalog product identifier.")
    quantity: PositiveQuantity = 1


class OrderInput(MutableDomainModel):
    order_id: NonEmptyString = Field(description="Stable order identifier.")
    lines: list[OrderLineInput] = Field(
        default_factory=list,
        description="Optional initial order lines; defaults to an empty draft.",
    )

    @classmethod
    def from_domain(cls, order: Order) -> OrderInput:
        return cls(
            order_id=order.order_id,
            lines=[OrderLineInput.from_domain(line) for line in order.lines],
        )

    def to_domain(self) -> Order:
        order = Order(order_id=self.order_id)
        for line in self.lines:
            order.add_product(line.to_product(), quantity=line.quantity)
        return order
