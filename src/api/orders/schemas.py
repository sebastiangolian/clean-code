from decimal import Decimal

from pydantic import Field

from application import RequestedItem
from base import StrictModel
from domain import Order, OrderItem, OrderStatus
from domain.types import NonEmptyText, PositiveQuantity


class OrderItemRequest(StrictModel):
    product_id: NonEmptyText
    quantity: PositiveQuantity = 1

    def to_requested_item(self) -> RequestedItem:
        return RequestedItem(product_id=self.product_id, quantity=self.quantity)


class CreateOrderRequest(StrictModel):
    order_id: NonEmptyText
    items: list[OrderItemRequest] = Field(default_factory=list)


class OrderItemResponse(StrictModel):
    product_id: str
    product_name: str
    manufacturer_id: str
    manufacturer_name: str
    quantity: int
    unit_price: Decimal
    currency: str
    total: Decimal

    @classmethod
    def from_domain(cls, item: OrderItem) -> OrderItemResponse:
        return cls(
            product_id=item.product_id,
            product_name=item.product_name,
            manufacturer_id=item.manufacturer_id,
            manufacturer_name=item.manufacturer_name,
            quantity=item.quantity,
            unit_price=item.unit_price.amount,
            currency=item.unit_price.currency,
            total=item.total.amount,
        )


class OrderResponse(StrictModel):
    order_id: str
    status: OrderStatus
    currency: str | None
    total: Decimal
    items: list[OrderItemResponse]

    @classmethod
    def from_domain(cls, order: Order) -> OrderResponse:
        return cls(
            order_id=order.order_id,
            status=order.status,
            currency=order.currency,
            total=order.total.amount if order.total else Decimal("0"),
            items=[OrderItemResponse.from_domain(item) for item in order.items],
        )
