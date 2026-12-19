"""Order aggregate root and order lifecycle management."""

from decimal import Decimal

from clean_code.domain.order_line import OrderLine
from clean_code.domain.order_status import OrderStatus
from clean_code.domain.product import Product


class InvalidOrderStateError(ValueError):
    """Raised when an operation is not allowed in the current order state."""


class Order:
    """An order aggregate that exclusively manages its lines and lifecycle.

    New orders start as drafts. Only drafts can be edited or submitted; submitted
    orders can be approved or cancelled. Approved and cancelled orders are terminal.
    """

    __slots__ = ("_order_id", "_lines", "_status")

    def __init__(self, order_id: str) -> None:
        """Create an empty draft order with a stable, non-empty identifier."""
        if not isinstance(order_id, str):
            raise TypeError("order_id must be a string")
        normalized_id = order_id.strip()
        if not normalized_id:
            raise ValueError("order_id must not be empty")
        self._order_id = normalized_id
        self._lines: list[OrderLine] = []
        self._status = OrderStatus.DRAFT

    @property
    def order_id(self) -> str:
        """Return the order identifier."""
        return self._order_id

    @property
    def status(self) -> OrderStatus:
        """Return the current lifecycle status."""
        return self._status

    @property
    def lines(self) -> tuple[OrderLine, ...]:
        """Return an immutable view of the order's lines."""
        return tuple(self._lines)

    @property
    def currency(self) -> str | None:
        """Return the order currency, or None while the order is empty."""
        if not self._lines:
            return None
        return self._lines[0].currency

    @property
    def total(self) -> Decimal:
        """Return the sum of all line totals."""
        return sum((line.total for line in self._lines), start=Decimal("0"))

    def _ensure_draft(self) -> None:
        """Reject modifications unless the order is still a draft."""
        if self._status is not OrderStatus.DRAFT:
            raise InvalidOrderStateError(
                f"order cannot be modified while status is '{self._status.value}'"
            )

    def add_product(self, product: Product, quantity: int = 1) -> None:
        """Add a product or increase its existing line quantity in draft state."""
        self._ensure_draft()
        new_line = OrderLine.from_product(product, quantity)
        if self._lines and new_line.currency != self.currency:
            raise ValueError("all products in an order must use the same currency")

        for index, existing_line in enumerate(self._lines):
            if existing_line.product_id == new_line.product_id:
                if (
                    existing_line.product_name != new_line.product_name
                    or existing_line.manufacturer_id != new_line.manufacturer_id
                    or existing_line.manufacturer_name != new_line.manufacturer_name
                    or existing_line.unit_price != new_line.unit_price
                    or existing_line.currency != new_line.currency
                ):
                    raise ValueError(
                        "a product identifier cannot have conflicting order data"
                    )
                self._lines[index] = OrderLine(
                    product_id=existing_line.product_id,
                    product_name=existing_line.product_name,
                    manufacturer_id=existing_line.manufacturer_id,
                    manufacturer_name=existing_line.manufacturer_name,
                    quantity=existing_line.quantity + new_line.quantity,
                    unit_price=existing_line.unit_price,
                    currency=existing_line.currency,
                )
                return

        self._lines.append(new_line)

    def remove_product(self, product_id: str) -> bool:
        """Remove a product line by identifier in draft state."""
        self._ensure_draft()
        if not isinstance(product_id, str):
            raise TypeError("product_id must be a string")
        normalized_id = product_id.strip()
        if not normalized_id:
            raise ValueError("product_id must not be empty")

        for index, line in enumerate(self._lines):
            if line.product_id == normalized_id:
                del self._lines[index]
                return True
        return False

    def submit(self) -> None:
        """Submit a non-empty draft order for approval."""
        self._ensure_draft()
        if not self._lines:
            raise InvalidOrderStateError("an empty order cannot be submitted")
        self._status = OrderStatus.SUBMITTED

    def approve(self) -> None:
        """Approve an order that has been submitted."""
        if self._status is not OrderStatus.SUBMITTED:
            raise InvalidOrderStateError(
                "only a submitted order can be approved"
            )
        self._status = OrderStatus.APPROVED

    def cancel(self) -> None:
        """Cancel a draft or submitted order."""
        if self._status not in (OrderStatus.DRAFT, OrderStatus.SUBMITTED):
            raise InvalidOrderStateError(
                f"order cannot be cancelled while status is '{self._status.value}'"
            )
        self._status = OrderStatus.CANCELLED
