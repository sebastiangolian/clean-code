"""Public API for the order, product, and manufacturer domain.

Import domain concepts from this package instead of depending on their
implementation modules. The package exposes the order aggregate, its immutable
line and lifecycle status, the product and manufacturer entities, and the
exception raised for invalid order-state operations.

Example:
    from decimal import Decimal

    from clean_code.domain import Manufacturer, Order, Product

    manufacturer = Manufacturer("acme", "Acme Ltd.")
    product = Product("widget", "Widget", manufacturer, Decimal("12.50"), "USD")
    order = Order("order-001")
    order.add_product(product, quantity=2)
"""

from clean_code.domain.manufacturer import Manufacturer
from clean_code.domain.order import InvalidOrderStateError, Order
from clean_code.domain.order_line import OrderLine
from clean_code.domain.order_status import OrderStatus
from clean_code.domain.product import Product

__all__ = [
    "InvalidOrderStateError",
    "Manufacturer",
    "Order",
    "OrderLine",
    "OrderStatus",
    "Product",
]
