from pydantic import Field

from base import DomainModel
from domain import Order, OrderLine
from domain.types import NonEmptyText, PositiveQuantity


class CreateOrderRequest(DomainModel):
    order_id: NonEmptyText
    lines: list[OrderLine] = Field(default_factory=list)

    def to_domain(self) -> Order:
        order = Order(order_id=self.order_id)
        for line in self.lines:
            order.add_line(line)
        return order


class AddOrderLineRequest(DomainModel):
    product_id: NonEmptyText
    quantity: PositiveQuantity = 1
