from collections.abc import Iterable, Mapping
from typing import Protocol

from domain.ordering.errors import InvalidOrderStateError, OrderItemNotFoundError
from domain.ordering.events import OrderApproved, OrderCancelled, OrderSubmitted
from domain.ordering.value_objects import (
    OrderItem,
    OrderStatus,
    PriceBreakdown,
    ProductSnapshot,
)
from domain.shared import Address, AggregateRoot, BusinessRuleError, Money
from domain.shared.validation import require_text

_EDITABLE_STATUSES = frozenset({OrderStatus.DRAFT})
_PRICED_STATUSES = frozenset({OrderStatus.SUBMITTED, OrderStatus.APPROVED})
_ALLOWED_TRANSITIONS = {
    OrderStatus.SUBMITTED: frozenset({OrderStatus.DRAFT}),
    OrderStatus.APPROVED: frozenset({OrderStatus.SUBMITTED}),
    OrderStatus.CANCELLED: frozenset({OrderStatus.DRAFT, OrderStatus.SUBMITTED}),
}


class OrderPricing(Protocol):
    def price(self, order: Order) -> PriceBreakdown: ...


class Order(AggregateRoot):
    def __init__(self, order_id: str, customer_id: str) -> None:
        require_text(order_id, "order id")
        require_text(customer_id, "customer id")
        self._id = order_id
        self._customer_id = customer_id
        self._items: list[OrderItem] = []
        self._status = OrderStatus.DRAFT
        self._agreed_price: PriceBreakdown | None = None
        self._shipping_address: Address | None = None

    @classmethod
    def restore(
        cls,
        order_id: str,
        customer_id: str,
        status: OrderStatus,
        items: Iterable[OrderItem],
        agreed_price: PriceBreakdown | None = None,
        shipping_address: Address | None = None,
    ) -> Order:
        order = cls(order_id, customer_id)
        for item in items:
            order._append_restored_item(item)
        order._status = status
        order._agreed_price = agreed_price
        order._shipping_address = shipping_address
        order._ensure_agreed_price_matches_status()
        order._ensure_shipping_address_fixed_with_price()
        order._ensure_draft_has_no_missing_stock()
        return order

    @property
    def id(self) -> str:
        return self._id

    @property
    def customer_id(self) -> str:
        return self._customer_id

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def items(self) -> tuple[OrderItem, ...]:
        return tuple(self._items)

    @property
    def currency(self) -> str | None:
        return self._items[0].product.unit_price.currency if self._items else None

    @property
    def subtotal(self) -> Money | None:
        if not self._items:
            return None
        first, *others = self._items
        return sum((item.total for item in others), start=first.total)

    @property
    def agreed_price(self) -> PriceBreakdown | None:
        return self._agreed_price

    @property
    def shipping_address(self) -> Address | None:
        return self._shipping_address

    def add_item(self, product: ProductSnapshot, quantity: int = 1) -> None:
        self._ensure_editable()
        self._merge_item(OrderItem(product=product, quantity=quantity))

    def remove_item(self, product_id: str) -> None:
        self._ensure_editable()
        del self._items[self._item_index_of(product_id)]

    def record_missing_stock(self, missing: Mapping[str, int]) -> None:
        if self._status is not OrderStatus.SUBMITTED:
            raise InvalidOrderStateError(
                f"missing stock can be recorded only for a submitted order, "
                f"not a '{self._status}' one"
            )
        items = list(self._items)
        for product_id, quantity in missing.items():
            index = self._item_index_of(product_id)
            items[index] = items[index].with_missing_quantity(quantity)
        self._items = items
        if all(item.missing_quantity == item.quantity for item in self._items):
            self.cancel()

    def submit(self, pricing: OrderPricing, shipping_address: Address) -> None:
        self._ensure_transition_allowed(OrderStatus.SUBMITTED)
        if not self._items:
            raise InvalidOrderStateError("an empty order cannot be submitted")
        agreed_price = pricing.price(self)
        self._agreed_price = agreed_price
        self._shipping_address = shipping_address
        self._status = OrderStatus.SUBMITTED
        self._record_event(OrderSubmitted(order_id=self._id, total=agreed_price.total))

    def approve(self) -> None:
        self._ensure_transition_allowed(OrderStatus.APPROVED)
        self._status = OrderStatus.APPROVED
        self._record_event(OrderApproved(order_id=self._id))

    def cancel(self) -> None:
        self._ensure_transition_allowed(OrderStatus.CANCELLED)
        self._status = OrderStatus.CANCELLED
        self._record_event(OrderCancelled(order_id=self._id))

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

    def _ensure_agreed_price_matches_status(self) -> None:
        if self._agreed_price is None:
            if self._status in _PRICED_STATUSES:
                raise BusinessRuleError(
                    f"a {self._status} order must have an agreed price"
                )
        elif (
            self._status is OrderStatus.DRAFT
            or self._agreed_price.subtotal != self.subtotal
        ):
            raise BusinessRuleError("the agreed price does not match the order")

    def _ensure_shipping_address_fixed_with_price(self) -> None:
        if (self._shipping_address is None) != (self._agreed_price is None):
            raise BusinessRuleError(
                "an order gets its shipping address and agreed price together"
            )

    def _ensure_draft_has_no_missing_stock(self) -> None:
        if self._status is OrderStatus.DRAFT and any(
            item.missing_quantity for item in self._items
        ):
            raise BusinessRuleError("a draft order cannot have missing stock")

    def _append_restored_item(self, item: OrderItem) -> None:
        if self._find_item_index(item.product.id) is not None:
            raise BusinessRuleError(
                f"product '{item.product.id}' appears more than once in an order"
            )
        self._ensure_same_currency(item)
        self._items.append(item)

    def _merge_item(self, item: OrderItem) -> None:
        self._ensure_same_currency(item)
        index = self._find_item_index(item.product.id)
        if index is None:
            self._items.append(item)
            return

        existing = self._items[index]
        if existing.product != item.product:
            raise BusinessRuleError(
                "a product identifier cannot have conflicting order data"
            )
        self._items[index] = existing.with_added_quantity(item.quantity)

    def _ensure_same_currency(self, item: OrderItem) -> None:
        if self._items and item.product.unit_price.currency != self.currency:
            raise BusinessRuleError(
                "all products in an order must use the same currency"
            )

    def _item_index_of(self, product_id: str) -> int:
        index = self._find_item_index(product_id)
        if index is None:
            raise OrderItemNotFoundError(
                f"order '{self._id}' has no item for product '{product_id}'"
            )
        return index

    def _find_item_index(self, product_id: str) -> int | None:
        return next(
            (
                index
                for index, item in enumerate(self._items)
                if item.product.id == product_id
            ),
            None,
        )
