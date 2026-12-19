from decimal import Decimal

from base import DomainModel
from domain import Order, OrderLine, OrderStatus


class OrderResponse(DomainModel):
    order_id: str
    status: OrderStatus
    currency: str | None
    total: Decimal
    lines: list[OrderLine]

    @classmethod
    def from_domain(cls, order: Order) -> OrderResponse:
        return cls(
            order_id=order.order_id,
            status=order.status,
            currency=order.currency,
            total=order.total,
            lines=list(order.lines),
        )
