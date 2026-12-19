from collections.abc import Callable, Iterable
from typing import NamedTuple

from application.errors import NotFoundError
from application.events import EventPublisher
from domain.catalog import Product, ProductRepository
from domain.ordering import Order, OrderRepository


class RequestedItem(NamedTuple):
    product_id: str
    quantity: int


class OrderService:
    def __init__(
        self,
        orders: OrderRepository,
        products: ProductRepository,
        events: EventPublisher,
    ) -> None:
        self._orders = orders
        self._products = products
        self._events = events

    def create(self, items: Iterable[RequestedItem] = ()) -> Order:
        order = Order(self._orders.next_id())
        for item in items:
            order.add_item(self._get_product(item.product_id), item.quantity)
        self._orders.save(order)
        return order

    def get(self, order_id: str) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise NotFoundError(f"order '{order_id}' was not found")
        return order

    def add_item(self, order_id: str, product_id: str, quantity: int) -> Order:
        return self._change(
            order_id,
            lambda order: order.add_item(self._get_product(product_id), quantity),
        )

    def remove_item(self, order_id: str, product_id: str) -> Order:
        return self._change(order_id, lambda order: order.remove_item(product_id))

    def submit(self, order_id: str) -> Order:
        return self._change(order_id, Order.submit)

    def approve(self, order_id: str) -> Order:
        return self._change(order_id, Order.approve)

    def cancel(self, order_id: str) -> Order:
        return self._change(order_id, Order.cancel)

    def _get_product(self, product_id: str) -> Product:
        product = self._products.get(product_id)
        if product is None:
            raise NotFoundError(f"product '{product_id}' was not found")
        return product

    def _change(self, order_id: str, change: Callable[[Order], None]) -> Order:
        order = self.get(order_id)
        change(order)
        self._orders.save(order)
        self._events.publish(order.pull_events())
        return order
