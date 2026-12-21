from collections.abc import Iterable, Mapping
from typing import NamedTuple

from application.ports import EventPublisher
from domain.catalog import ProductRepository
from domain.customers import Customer, CustomerRepository
from domain.ordering import (
    Order,
    OrderPricing,
    OrderRepository,
    PriceBreakdown,
    ProductSnapshot,
)
from domain.shared import NotFoundError


class RequestedItem(NamedTuple):
    product_id: str
    quantity: int


class OrderService:
    def __init__(
        self,
        orders: OrderRepository,
        products: ProductRepository,
        customers: CustomerRepository,
        events: EventPublisher,
        pricing: OrderPricing,
    ) -> None:
        self._orders = orders
        self._products = products
        self._customers = customers
        self._events = events
        self._pricing = pricing

    def create(self, customer_id: str, items: Iterable[RequestedItem] = ()) -> Order:
        self._customer(customer_id)
        order = Order(self._orders.next_id(), customer_id)
        for item in items:
            order.add_item(self._snapshot_of(item.product_id), item.quantity)
        self._orders.save(order)
        return order

    def get(self, order_id: str) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise NotFoundError(f"order '{order_id}' was not found")
        return order

    def add_item(self, order_id: str, product_id: str, quantity: int) -> Order:
        order = self.get(order_id)
        order.add_item(self._snapshot_of(product_id), quantity)
        self._save(order)
        return order

    def remove_item(self, order_id: str, product_id: str) -> Order:
        order = self.get(order_id)
        order.remove_item(product_id)
        self._save(order)
        return order

    def price(self, order: Order) -> PriceBreakdown | None:
        if order.agreed_price is not None:
            return order.agreed_price
        if not order.items:
            return None
        return self._pricing.price(order)

    def submit(self, order_id: str) -> Order:
        order = self.get(order_id)
        customer = self._customer(order.customer_id)
        customer.ensure_can_order()
        order.submit(self._pricing, customer.shipping_address)
        self._save(order)
        return order

    def approve(self, order_id: str) -> Order:
        order = self.get(order_id)
        order.approve()
        self._save(order)
        return order

    def cancel(self, order_id: str) -> Order:
        order = self.get(order_id)
        order.cancel()
        self._save(order)
        return order

    def record_missing_stock(self, order_id: str, missing: Mapping[str, int]) -> Order:
        order = self.get(order_id)
        order.record_missing_stock(missing)
        self._save(order)
        return order

    def _customer(self, customer_id: str) -> Customer:
        customer = self._customers.get(customer_id)
        if customer is None:
            raise NotFoundError(f"customer '{customer_id}' was not found")
        return customer

    def _snapshot_of(self, product_id: str) -> ProductSnapshot:
        product = self._products.get(product_id)
        if product is None:
            raise NotFoundError(f"product '{product_id}' was not found")
        return ProductSnapshot(
            id=product.id,
            name=product.name,
            manufacturer_id=product.manufacturer.id,
            manufacturer_name=product.manufacturer.name,
            unit_price=product.unit_price,
        )

    def _save(self, order: Order) -> None:
        self._orders.save(order)
        self._events.publish(order.pull_events())
