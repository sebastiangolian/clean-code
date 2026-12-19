from decimal import Decimal

from pydantic import Field

from application import RequestedLine
from base import StrictModel
from domain import Order, OrderLine, OrderStatus
from domain.types import NonEmptyText, PositiveQuantity


class OrderLineRequest(StrictModel):
    product_id: NonEmptyText
    quantity: PositiveQuantity = 1

    def to_requested_line(self) -> RequestedLine:
        return RequestedLine(product_id=self.product_id, quantity=self.quantity)


class CreateOrderRequest(StrictModel):
    order_id: NonEmptyText
    lines: list[OrderLineRequest] = Field(default_factory=list)


class OrderLineResponse(StrictModel):
    product_id: str
    product_name: str
    manufacturer_id: str
    manufacturer_name: str
    quantity: int
    unit_price: Decimal
    currency: str
    total: Decimal

    @classmethod
    def from_domain(cls, line: OrderLine) -> OrderLineResponse:
        return cls(
            product_id=line.product_id,
            product_name=line.product_name,
            manufacturer_id=line.manufacturer_id,
            manufacturer_name=line.manufacturer_name,
            quantity=line.quantity,
            unit_price=line.unit_price,
            currency=line.currency,
            total=line.total,
        )


class OrderResponse(StrictModel):
    order_id: str
    status: OrderStatus
    currency: str | None
    total: Decimal
    lines: list[OrderLineResponse]

    @classmethod
    def from_domain(cls, order: Order) -> OrderResponse:
        return cls(
            order_id=order.order_id,
            status=order.status,
            currency=order.currency,
            total=order.total,
            lines=[OrderLineResponse.from_domain(line) for line in order.lines],
        )
