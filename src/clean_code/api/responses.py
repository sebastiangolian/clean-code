from decimal import Decimal

from clean_code.base import DomainModel
from clean_code.domain import Order, OrderLine, OrderStatus, Product


class ManufacturerResponse(DomainModel):
    manufacturer_id: str
    name: str


class ProductResponse(DomainModel):
    product_id: str
    name: str
    manufacturer: ManufacturerResponse
    unit_price: Decimal
    currency: str

    @classmethod
    def from_domain(cls, product: Product) -> ProductResponse:
        return cls(
            product_id=product.product_id,
            name=product.name,
            manufacturer=ManufacturerResponse(
                manufacturer_id=product.manufacturer.manufacturer_id,
                name=product.manufacturer.name,
            ),
            unit_price=product.unit_price,
            currency=product.currency,
        )


class OrderLineResponse(DomainModel):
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


class OrderResponse(DomainModel):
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
