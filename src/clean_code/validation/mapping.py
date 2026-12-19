
from clean_code.domain import Manufacturer, Order, OrderLine, Product
from clean_code.validation.models import (
    ManufacturerInput,
    OrderInput,
    OrderLineInput,
    ProductInput,
)


def manufacturer_to_domain(data: ManufacturerInput) -> Manufacturer:
    order = Order(order_id=data.order_id)
    for line in data.lines:
        product = Product(
            product_id=line.product_id,
            name=line.product_name,
            manufacturer=Manufacturer(
                manufacturer_id=line.manufacturer_id,
                name=line.manufacturer_name,
            ),
            unit_price=line.unit_price,
            currency=line.currency,
        )
        order.add_product(product, quantity=line.quantity)
    return order


def order_from_domain(entity: Order) -> OrderInput:
    return OrderInput(
        order_id=entity.order_id,
        lines=[order_line_from_domain(line) for line in entity.lines],
    )
