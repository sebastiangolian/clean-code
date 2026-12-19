from typing import NamedTuple

from domain import Order, OrderLine, OrderStatus, Product


class InMemoryProductRepository:
    def __init__(self) -> None:
        self._products: dict[str, Product] = {}

    def get(self, product_id: str) -> Product | None:
        return self._products.get(product_id)

    def save(self, product: Product) -> None:
        self._products[product.product_id] = product


class _OrderRecord(NamedTuple):
    status: OrderStatus
    lines: tuple[OrderLine, ...]


class InMemoryOrderRepository:
    def __init__(self) -> None:
        self._orders: dict[str, _OrderRecord] = {}

    def get(self, order_id: str) -> Order | None:
        record = self._orders.get(order_id)
        if record is None:
            return None
        return Order.restore(order_id, record.status, record.lines)

    def save(self, order: Order) -> None:
        self._orders[order.order_id] = _OrderRecord(order.status, order.lines)
