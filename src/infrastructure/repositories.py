from threading import Lock
from typing import NamedTuple
from uuid import uuid4

from domain.catalog import Product, ProductRepository
from domain.inventory import StockItem, StockItemRepository
from domain.ordering import (
    Order,
    OrderItem,
    OrderRepository,
    OrderStatus,
    PriceBreakdown,
)
from domain.shared import ConcurrentChangeError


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
    agreed_price: PriceBreakdown | None


class InMemoryOrderRepository(OrderRepository):
    def __init__(self) -> None:
        self._orders: dict[str, _OrderRecord] = {}

    def get(self, order_id: str) -> Order | None:
        record = self._orders.get(order_id)
        if record is None:
            return None
        return Order.restore(order_id, record.status, record.items, record.agreed_price)

    def next_id(self) -> str:
        return str(uuid4())

    def save(self, order: Order) -> None:
        self._orders[order.id] = _OrderRecord(
            order.status, order.items, order.agreed_price
        )


class _StockItemRecord(NamedTuple):
    on_hand: int
    reservations: dict[str, int]
    version: int


class InMemoryStockItemRepository(StockItemRepository):
    def __init__(self) -> None:
        self._stock_items: dict[str, _StockItemRecord] = {}
        self._lock = Lock()

    def get(self, product_id: str) -> StockItem | None:
        record = self._stock_items.get(product_id)
        if record is None:
            return None
        return StockItem.restore(
            product_id, record.on_hand, record.reservations, version=record.version
        )

    def save(self, stock_item: StockItem) -> None:
        with self._lock:
            record = self._stock_items.get(stock_item.product_id)
            stored_version = record.version if record else 0
            if stock_item.version != stored_version:
                raise ConcurrentChangeError(
                    f"stock of '{stock_item.product_id}' was changed by another "
                    f"request, try again"
                )
            self._stock_items[stock_item.product_id] = _StockItemRecord(
                stock_item.on_hand, dict(stock_item.reservations), stored_version + 1
            )
