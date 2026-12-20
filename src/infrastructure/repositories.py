from typing import NamedTuple
from uuid import uuid4

from domain.catalog import Product, ProductRepository
from domain.ordering import (
    Order,
    OrderItem,
    OrderRepository,
    OrderStatus,
    PriceBreakdown,
)


class InMemoryProductRepository(ProductRepository):
    def __init__(self) -> None:
        self._products: dict[str, Product] = {}

    def get(self, product_id: str) -> Product | None:
        return self._products.get(product_id)

    def save(self, product: Product) -> None:
        self._products[product.id] = product

    def delete(self, product_id: str) -> None:
        self._products.pop(product_id, None)


class _OrderRecord(NamedTuple):
    status: OrderStatus
    items: tuple[OrderItem, ...]
    price: PriceBreakdown | None


class InMemoryOrderRepository(OrderRepository):
    def __init__(self) -> None:
        self._orders: dict[str, _OrderRecord] = {}

    def get(self, order_id: str) -> Order | None:
        record = self._orders.get(order_id)
        if record is None:
            return None
        return Order.restore(order_id, record.status, record.items, record.price)

    def next_id(self) -> str:
        return str(uuid4())

    def save(self, order: Order) -> None:
        self._orders[order.id] = _OrderRecord(order.status, order.items, order.price)
