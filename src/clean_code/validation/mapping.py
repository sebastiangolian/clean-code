"""Explicit mappings between Pydantic input models and domain objects.

This module is the application boundary: Pydantic models stay outside the
 domain package, while domain constructors and aggregate methods remain the
single source of truth for domain invariants.
"""

from clean_code.domain import Manufacturer, Order, OrderLine, Product
from clean_code.validation.models import (
    ManufacturerInput,
    OrderInput,
    OrderLineInput,
    ProductInput,
)


def manufacturer_to_domain(data: ManufacturerInput) -> Manufacturer:
    """Create a domain manufacturer from validated input."""
    return Manufacturer(manufacturer_id=data.manufacturer_id, name=data.name)


def manufacturer_from_domain(entity: Manufacturer) -> ManufacturerInput:
    """Create a validated input representation from a domain manufacturer."""
    return ManufacturerInput(
        manufacturer_id=entity.manufacturer_id,
        name=entity.name,
    )


def product_to_domain(data: ProductInput) -> Product:
    """Create a domain product, delegating invariants to domain constructors."""
    return Product(
        product_id=data.product_id,
        name=data.name,
        manufacturer=manufacturer_to_domain(data.manufacturer),
        unit_price=data.unit_price,
        currency=data.currency,
    )


def product_from_domain(entity: Product) -> ProductInput:
    """Create a validated input representation from a domain product."""
    return ProductInput(
        product_id=entity.product_id,
        name=entity.name,
        manufacturer=manufacturer_from_domain(entity.manufacturer),
        unit_price=entity.unit_price,
        currency=entity.currency,
    )


def order_line_to_domain(data: OrderLineInput) -> OrderLine:
    """Create a domain order-line snapshot from validated input."""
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
    """Create a validated input representation from a domain order line."""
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
    """Build a draft order by applying each validated line through its aggregate.

    Reconstructing the product from the line's immutable snapshot lets
    Order.add_product enforce currency consistency and duplicate-ID snapshot
    rules rather than duplicating those business rules in this mapper.
    """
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
    """Create a validated request representation of an order's current lines.

    The request model represents order creation only; lifecycle status is not
    included, so converting it back and then mapping to the domain creates a
    new draft rather than restoring the original lifecycle state.
    """
    return OrderInput(
        order_id=entity.order_id,
        lines=[order_line_from_domain(line) for line in entity.lines],
    )
