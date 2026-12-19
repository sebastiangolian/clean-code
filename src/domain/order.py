from collections.abc import Iterable
from decimal import Decimal
from typing import Annotated

from pydantic import ConfigDict, Field, PrivateAttr

from base import Entity, StrictModel
from domain.errors import BusinessRuleError, InvalidOrderStateError
from domain.order_line import OrderLine
from domain.order_status import OrderStatus
from domain.product import Product
from domain.types import NonEmptyText


class Order(Entity, StrictModel):
    model_config = ConfigDict(frozen=False)

    order_id: Annotated[NonEmptyText, Field(frozen=True)]

    _lines: list[OrderLine] = PrivateAttr(default_factory=list)
    _status: OrderStatus = PrivateAttr(default=OrderStatus.DRAFT)

    @classmethod
    def restore(
        cls, order_id: str, status: OrderStatus, lines: Iterable[OrderLine]
    ) -> Order:
        order = cls(order_id=order_id)
        for line in lines:
            order._add_line(line)
        order._status = status
        return order

    def _identity(self) -> object:
        return self.order_id

    @property
    def status(self) -> OrderStatus:
        return self._status

    @property
    def lines(self) -> tuple[OrderLine, ...]:
        return tuple(self._lines)

    @property
    def currency(self) -> str | None:
        if not self._lines:
            return None
        return self._lines[0].currency

    @property
    def total(self) -> Decimal:
        return sum((line.total for line in self._lines), start=Decimal("0"))

    def _ensure_draft(self) -> None:
        if self._status is not OrderStatus.DRAFT:
            raise InvalidOrderStateError(
                f"order cannot be modified while status is '{self._status.value}'"
            )

    def add_product(self, product: Product, quantity: int = 1) -> None:
        self._add_line(OrderLine.from_product(product, quantity))

    def _add_line(self, new_line: OrderLine) -> None:
        self._ensure_draft()
        if self._lines and new_line.currency != self.currency:
            raise BusinessRuleError(
                "all products in an order must use the same currency"
            )

        for index, existing_line in enumerate(self._lines):
            if existing_line.product_id == new_line.product_id:
                if not existing_line.has_same_product_snapshot(new_line):
                    raise BusinessRuleError(
                        "a product identifier cannot have conflicting order data"
                    )
                self._lines[index] = existing_line.with_added_quantity(
                    new_line.quantity
                )
                return

        self._lines.append(new_line)

    def remove_product(self, product_id: str) -> bool:
        self._ensure_draft()
        for index, line in enumerate(self._lines):
            if line.product_id == product_id:
                del self._lines[index]
                return True
        return False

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
