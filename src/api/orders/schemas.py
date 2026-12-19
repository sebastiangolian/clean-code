from decimal import Decimal

from pydantic import Field

from api.fields import NonEmptyText, PositiveQuantity, StrictModel
from application import RequestedItem
from domain.ordering import Order, OrderItem, OrderStatus


class OrderItemRequest(StrictModel):
    product_id: NonEmptyText
    quantity: PositiveQuantity = 1

    def to_requested_item(self) -> RequestedItem:
        return RequestedItem(product_id=self.product_id, quantity=self.quantity)


class CreateOrderRequest(StrictModel):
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
            product_id=item.product.id,
            product_name=item.product.name,
            manufacturer_id=item.product.manufacturer_id,
            manufacturer_name=item.product.manufacturer_name,
            quantity=item.quantity,
            unit_price=item.product.unit_price.amount,
            currency=item.product.unit_price.currency,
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
            order_id=order.id,
            status=order.status,
            currency=order.currency,
            total=order.total.amount if order.total else Decimal("0"),
            items=[OrderItemResponse.from_domain(item) for item in order.items],
        )
