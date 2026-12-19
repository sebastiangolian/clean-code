from collections.abc import Iterable
from decimal import Decimal

from base import Entity
from domain.errors import (
    BusinessRuleError,
    InvalidOrderStateError,
    OrderLineNotFoundError,
)
from domain.order_line import OrderLine
from domain.order_status import OrderStatus
from domain.product import Product


class Order(Entity):
    def __init__(self, order_id: str) -> None:
        order_id = order_id.strip()
        if not order_id:
            raise BusinessRuleError("an order id must not be empty")
        self._order_id = order_id
        self._lines: list[OrderLine] = []
        self._status = OrderStatus.DRAFT

    @classmethod
    def restore(
        cls, order_id: str, status: OrderStatus, lines: Iterable[OrderLine]
    ) -> Order:
        order = cls(order_id)
        for line in lines:
            order._merge_line(line)
        order._status = status
        return order

    @property
    def order_id(self) -> str:
        return self._order_id

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def lines(self) -> tuple[OrderLine, ...]:
        return tuple(self._lines)

    @property
    def currency(self) -> str | None:
        return self._lines[0].currency if self._lines else None

    @property
    def total(self) -> Decimal:
        return sum((line.total for line in self._lines), start=Decimal("0"))

    def add_line(self, product: Product, quantity: int = 1) -> None:
        self._ensure_draft()
        self._merge_line(OrderLine.from_product(product, quantity))

    def remove_line(self, product_id: str) -> None:
        self._ensure_draft()
        index = self._find_line_index(product_id)
        if index is None:
            raise OrderLineNotFoundError(
                f"order '{self._order_id}' has no line for product '{product_id}'"
            )
        del self._lines[index]

    def submit(self) -> None:
        self._ensure_draft()
        if not self._lines:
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

    def _merge_line(self, line: OrderLine) -> None:
        self._ensure_same_currency(line)
        index = self._find_line_index(line.product_id)
        if index is None:
            self._lines.append(line)
            return

        existing = self._lines[index]
        if not existing.has_same_product_snapshot(line):
            raise BusinessRuleError(
                "a product identifier cannot have conflicting order data"
            )
        self._lines[index] = existing.with_added_quantity(line.quantity)

    def _ensure_same_currency(self, line: OrderLine) -> None:
        if self._lines and line.currency != self.currency:
            raise BusinessRuleError(
                "all products in an order must use the same currency"
            )

    def _find_line_index(self, product_id: str) -> int | None:
        return next(
            (
                index
                for index, line in enumerate(self._lines)
                if line.product_id == product_id
            ),
            None,
        )
