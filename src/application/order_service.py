from collections.abc import Callable, Iterable
from typing import NamedTuple

from application.errors import AlreadyExistsError, NotFoundError
from application.repositories import OrderRepository, ProductRepository
from domain import Order, Product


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
        order = Order(order_id=order_id)
        for line in lines:
            order.add_product(self._get_product(line.product_id), line.quantity)
        self._orders.save(order)
        return order

    def get(self, order_id: str) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise NotFoundError(f"order '{order_id}' was not found")
        return order

    def add_product(self, order_id: str, product_id: str, quantity: int) -> Order:
        order = self.get(order_id)
        order.add_product(self._get_product(product_id), quantity)
        self._orders.save(order)
        return order

    def remove_product(self, order_id: str, product_id: str) -> Order:
        order = self.get(order_id)
        if not order.remove_product(product_id):
            raise NotFoundError(
                f"order '{order_id}' has no line for product '{product_id}'"
            )
        self._orders.save(order)
        return order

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
        return order
