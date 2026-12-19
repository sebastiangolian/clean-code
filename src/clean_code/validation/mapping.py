from clean_code.domain import Manufacturer, Order, OrderLine, Product
from clean_code.validation.models import (
    ManufacturerInput,
    OrderInput,
    OrderLineInput,
    ProductInput,
)


def manufacturer_to_domain(data: ManufacturerInput) -> Manufacturer:
    return Manufacturer(manufacturer_id=data.manufacturer_id, name=data.name)


def manufacturer_from_domain(entity: Manufacturer) -> ManufacturerInput:
    return ManufacturerInput(
        manufacturer_id=entity.manufacturer_id,
        name=entity.name,
    )


def product_to_domain(data: ProductInput) -> Product:
    return Product(
        product_id=data.product_id,
        name=data.name,
        manufacturer=manufacturer_to_domain(data.manufacturer),
        unit_price=data.unit_price,
        currency=data.currency,
    )


def product_from_domain(entity: Product) -> ProductInput:
    return ProductInput(
        product_id=entity.product_id,
        name=entity.name,
        manufacturer=manufacturer_from_domain(entity.manufacturer),
        unit_price=entity.unit_price,
        currency=entity.currency,
    )


def order_line_to_domain(data: OrderLineInput) -> OrderLine:
    return OrderLine(
        product_id=data.product_id,
        product_name=data.product_name,
        manufacturer_id=data.manufacturer_id,
        manufacturer_name=data.manufacturer_name,
        quantity=data.quantity,
        unit_price=data.unit_price,
        currency=data.currency,
    )


def order_line_from_domain(entity: OrderLine) -> OrderLineInput:
    return OrderLineInput(
        product_id=entity.product_id,
        product_name=entity.product_name,
        manufacturer_id=entity.manufacturer_id,
        manufacturer_name=entity.manufacturer_name,
        quantity=entity.quantity,
        unit_price=entity.unit_price,
        currency=entity.currency,
    )


def order_to_domain(data: OrderInput) -> Order:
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
