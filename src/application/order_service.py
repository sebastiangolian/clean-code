from collections.abc import Callable, Iterable
from typing import NamedTuple

from application.errors import AlreadyExistsError, NotFoundError
from application.product_service import require_product
from application.repositories import OrderRepository, ProductRepository
from domain import Order


class RequestedLine(NamedTuple):
    product_id: str
    quantity: int


class OrderService:
    def __init__(self, orders: OrderRepository, products: ProductRepository) -> None:
        self._orders = orders
        self._products = products

    def create(self, order_id: str, lines: Iterable[RequestedLine] = ()) -> Order:
        if self._orders.get(order_id) is not None:
            raise AlreadyExistsError(f"order '{order_id}' already exists")
        order = Order(order_id)
        for line in lines:
            order.add_line(
                require_product(self._products, line.product_id), line.quantity
            )
        self._orders.save(order)
        return order

    def get(self, order_id: str) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise NotFoundError(f"order '{order_id}' was not found")
        return order

    def add_line(self, order_id: str, product_id: str, quantity: int) -> Order:
        return self._change(
            order_id,
            lambda order: order.add_line(
                require_product(self._products, product_id), quantity
            ),
        )

    def remove_line(self, order_id: str, product_id: str) -> Order:
        return self._change(order_id, lambda order: order.remove_line(product_id))

    def submit(self, order_id: str) -> Order:
        return self._change(order_id, Order.submit)

    def approve(self, order_id: str) -> Order:
        return self._change(order_id, Order.approve)

    def cancel(self, order_id: str) -> Order:
        return self._change(order_id, Order.cancel)

    def _change(self, order_id: str, change: Callable[[Order], None]) -> Order:
        order = self.get(order_id)
        change(order)
        self._orders.save(order)
        return order
