from decimal import Decimal

from pydantic import Field

from api.customers.schemas import AddressData
from api.fields import MoneyAmount, NonEmptyText, PositiveQuantity, StrictModel
from application import RequestedItem
from domain.ordering import Order, OrderItem, OrderStatus, PriceBreakdown


class OrderItemRequest(StrictModel):
    product_id: NonEmptyText
    quantity: PositiveQuantity = 1

    def to_requested_item(self) -> RequestedItem:
        return RequestedItem(product_id=self.product_id, quantity=self.quantity)


class CreateOrderRequest(StrictModel):
    customer_id: NonEmptyText
    items: list[OrderItemRequest] = Field(default_factory=list)


class OrderItemResponse(StrictModel):
    product_id: str
    product_name: str
    manufacturer_id: str
    manufacturer_name: str
    quantity: int
    missing_quantity: int
    unit_price: MoneyAmount
    currency: str
    total: MoneyAmount

    @classmethod
    def from_domain(cls, item: OrderItem) -> OrderItemResponse:
        return cls(
            product_id=item.product.id,
            product_name=item.product.name,
            manufacturer_id=item.product.manufacturer_id,
            manufacturer_name=item.product.manufacturer_name,
            quantity=item.quantity,
            missing_quantity=item.missing_quantity,
            unit_price=item.product.unit_price.amount,
            currency=item.product.unit_price.currency,
            total=item.total.amount,
        )


class OrderResponse(StrictModel):
    order_id: str
    customer_id: str
    status: OrderStatus
    currency: str | None
    subtotal: MoneyAmount
    discount: MoneyAmount
    total: MoneyAmount
    items: list[OrderItemResponse]
    shipping_address: AddressData | None

    @classmethod
    def from_domain(cls, order: Order, price: PriceBreakdown | None) -> OrderResponse:
        zero = Decimal("0")
        return cls(
            order_id=order.id,
            customer_id=order.customer_id,
            status=order.status,
            currency=order.currency,
            subtotal=price.subtotal.amount if price else zero,
            discount=price.discount.amount if price else zero,
            total=price.total.amount if price else zero,
            items=[OrderItemResponse.from_domain(item) for item in order.items],
            shipping_address=(
                AddressData.from_domain(order.shipping_address)
                if order.shipping_address
                else None
            ),
        )
