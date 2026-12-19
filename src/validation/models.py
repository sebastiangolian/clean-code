from pydantic import Field

from base import DomainModel
from domain import Manufacturer, Order, Product
from domain.types import CurrencyCode, NonEmptyText, NonNegativeAmount, PositiveQuantity


class ProductInput(DomainModel):
    product_id: NonEmptyText
    name: NonEmptyText
    manufacturer: Manufacturer
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    def to_domain(self) -> Product:
        return Product(
            product_id=self.product_id,
            name=self.name,
            manufacturer=self.manufacturer,
            unit_price=self.unit_price,
            currency=self.currency,
        )


class OrderLineInput(DomainModel):
    product_id: NonEmptyText
    product_name: NonEmptyText
    manufacturer_id: NonEmptyText
    manufacturer_name: NonEmptyText
    quantity: PositiveQuantity
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    def to_product(self) -> Product:
        return Product(
            product_id=self.product_id,
            name=self.product_name,
            manufacturer=Manufacturer(
                manufacturer_id=self.manufacturer_id, name=self.manufacturer_name
            ),
            unit_price=self.unit_price,
            currency=self.currency,
        )


class AddOrderLineInput(DomainModel):
    product_id: NonEmptyText
    quantity: PositiveQuantity = 1


class OrderInput(DomainModel):
    order_id: NonEmptyText
    lines: list[OrderLineInput] = Field(default_factory=list)

    def to_domain(self) -> Order:
        order = Order(order_id=self.order_id)
        for line in self.lines:
            order.add_product(line.to_product(), quantity=line.quantity)
        return order
