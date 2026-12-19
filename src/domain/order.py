from collections.abc import Iterable
from decimal import Decimal

from base import Entity
from domain.errors import (
    BusinessRuleError,
    InvalidOrderStateError,
    OrderItemNotFoundError,
)
from domain.order_item import OrderItem
from domain.order_status import OrderStatus
from domain.product import Product


class Order(Entity):
    def __init__(self, order_id: str) -> None:
        order_id = order_id.strip()
        if not order_id:
            raise BusinessRuleError("an order id must not be empty")
        self._order_id = order_id
        self._items: list[OrderItem] = []
        self._status = OrderStatus.DRAFT

    @classmethod
    def restore(
        cls, order_id: str, status: OrderStatus, items: Iterable[OrderItem]
    ) -> Order:
        order = cls(order_id)
        for item in items:
            order._merge_item(item)
        order._status = status
        return order

    @property
    def order_id(self) -> str:
        return self._order_id

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def items(self) -> tuple[OrderItem, ...]:
        return tuple(self._items)

    @property
    def currency(self) -> str | None:
        return self._items[0].currency if self._items else None

    @property
    def total(self) -> Decimal:
        return sum((item.total for item in self._items), start=Decimal("0"))

    def add_item(self, product: Product, quantity: int = 1) -> None:
        self._ensure_draft()
        self._merge_item(OrderItem.from_product(product, quantity))

    def remove_item(self, product_id: str) -> None:
        self._ensure_draft()
        index = self._find_item_index(product_id)
        if index is None:
            raise OrderItemNotFoundError(
                f"order '{self._order_id}' has no item for product '{product_id}'"
            )
        del self._items[index]

    def submit(self) -> None:
        self._ensure_draft()
        if not self._items:
            raise InvalidOrderStateError("an empty order cannot be submitted")
        self._status = OrderStatus.SUBMITTED

    def approve(self) -> None:
        if self._status is not OrderStatus.SUBMITTED:
            raise InvalidOrderStateError("only a submitted order can be approved")
        self._status = OrderStatus.APPROVED

    def cancel(self) -> None:
        if self._status not in (OrderStatus.DRAFT, OrderStatus.SUBMITTED):
            raise InvalidOrderStateError(
                f"order cannot be cancelled while status is '{self._status.value}'"
            )
        self._status = OrderStatus.CANCELLED

    def _identity(self) -> object:
        return self._order_id

    def _ensure_draft(self) -> None:
        if self._status is not OrderStatus.DRAFT:
            raise InvalidOrderStateError(
                f"order cannot be modified while status is '{self._status.value}'"
            )

    def _merge_item(self, item: OrderItem) -> None:
        self._ensure_same_currency(item)
        index = self._find_item_index(item.product_id)
        if index is None:
            self._items.append(item)
            return

        existing = self._items[index]
        if not existing.has_same_product_snapshot(item):
            raise BusinessRuleError(
                "a product identifier cannot have conflicting order data"
            )
        self._items[index] = existing.with_added_quantity(item.quantity)

    def _ensure_same_currency(self, item: OrderItem) -> None:
        if self._items and item.currency != self.currency:
            raise BusinessRuleError(
                "all products in an order must use the same currency"
            )

    def _find_item_index(self, product_id: str) -> int | None:
        return next(
            (
                index
                for index, item in enumerate(self._items)
                if item.product_id == product_id
            ),
            None,
        )
