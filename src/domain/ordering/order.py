from collections.abc import Iterable

from base import Entity
from domain.catalog import Product
from domain.ordering.errors import InvalidOrderStateError, OrderItemNotFoundError
from domain.ordering.events import OrderApproved, OrderCancelled, OrderSubmitted
from domain.ordering.order_item import OrderItem
from domain.ordering.order_status import OrderStatus
from domain.shared import BusinessRuleError, DomainEvent, Money

_EDITABLE_STATUSES = frozenset({OrderStatus.DRAFT})
_ALLOWED_TRANSITIONS = {
    OrderStatus.SUBMITTED: frozenset({OrderStatus.DRAFT}),
    OrderStatus.APPROVED: frozenset({OrderStatus.SUBMITTED}),
    OrderStatus.CANCELLED: frozenset({OrderStatus.DRAFT, OrderStatus.SUBMITTED}),
}


class Order(Entity):
    def __init__(self, order_id: str) -> None:
        order_id = order_id.strip()
        if not order_id:
            raise BusinessRuleError("an order id must not be empty")
        self._id = order_id
        self._items: list[OrderItem] = []
        self._status = OrderStatus.DRAFT
        self._events: list[DomainEvent] = []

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
    def id(self) -> str:
        return self._id

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def items(self) -> tuple[OrderItem, ...]:
        return tuple(self._items)

    @property
    def currency(self) -> str | None:
        return self._items[0].unit_price.currency if self._items else None

    @property
    def total(self) -> Money | None:
        if not self._items:
            return None
        first, *others = self._items
        return sum((item.total for item in others), start=first.total)

    def add_item(self, product: Product, quantity: int = 1) -> None:
        self._ensure_editable()
        self._merge_item(OrderItem.from_product(product, quantity))

    def remove_item(self, product_id: str) -> None:
        self._ensure_editable()
        index = self._find_item_index(product_id)
        if index is None:
            raise OrderItemNotFoundError(
                f"order '{self._id}' has no item for product '{product_id}'"
            )
        del self._items[index]

    def submit(self) -> None:
        self._ensure_transition_allowed(OrderStatus.SUBMITTED)
        total = self.total
        if total is None:
            raise InvalidOrderStateError("an empty order cannot be submitted")
        self._status = OrderStatus.SUBMITTED
        self._events.append(OrderSubmitted(order_id=self._id, total=total))

    def approve(self) -> None:
        self._ensure_transition_allowed(OrderStatus.APPROVED)
        self._status = OrderStatus.APPROVED
        self._events.append(OrderApproved(order_id=self._id))

    def cancel(self) -> None:
        self._ensure_transition_allowed(OrderStatus.CANCELLED)
        self._status = OrderStatus.CANCELLED
        self._events.append(OrderCancelled(order_id=self._id))

    def pull_events(self) -> tuple[DomainEvent, ...]:
        events = tuple(self._events)
        self._events.clear()
        return events

    def _identity(self) -> object:
        return self._id

    def _ensure_editable(self) -> None:
        if self._status not in _EDITABLE_STATUSES:
            raise InvalidOrderStateError(
                f"order cannot be modified while status is '{self._status}'"
            )

    def _ensure_transition_allowed(self, target: OrderStatus) -> None:
        if self._status not in _ALLOWED_TRANSITIONS[target]:
            raise InvalidOrderStateError(
                f"order cannot change status from '{self._status}' to '{target}'"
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
        if self._items and item.unit_price.currency != self.currency:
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
