from collections.abc import Mapping
from types import MappingProxyType

from domain.inventory.errors import InsufficientStockError
from domain.shared import AggregateRoot, BusinessRuleError
from domain.shared.validation import require_positive_quantity, require_text


class StockItem(AggregateRoot):
    def __init__(self, product_id: str) -> None:
        require_text(product_id, "product id")
        self._product_id = product_id
        self._on_hand = 0
        self._reservations: dict[str, int] = {}

    @classmethod
    def restore(
        cls, product_id: str, on_hand: int, reservations: Mapping[str, int]
    ) -> StockItem:
        stock_item = cls(product_id)
        for quantity in reservations.values():
            require_positive_quantity(quantity)
        stock_item._on_hand = on_hand
        stock_item._reservations = dict(reservations)
        stock_item._ensure_reserved_within_on_hand()
        return stock_item

    @property
    def product_id(self) -> str:
        return self._product_id

    @property
    def on_hand(self) -> int:
        return self._on_hand

    @property
    def reservations(self) -> Mapping[str, int]:
        return MappingProxyType(self._reservations)

    @property
    def reserved(self) -> int:
        return sum(self._reservations.values())

    @property
    def available(self) -> int:
        return self._on_hand - self.reserved

    def restock(self, quantity: int) -> None:
        require_positive_quantity(quantity)
        self._on_hand += quantity

    def reserve(self, order_id: str, quantity: int) -> None:
        require_text(order_id, "order id")
        require_positive_quantity(quantity)
        reserved = self._reservations.get(order_id)
        if reserved == quantity:
            return
        if reserved is not None:
            raise BusinessRuleError(
                f"order '{order_id}' already has {reserved} of "
                f"'{self._product_id}' reserved"
            )
        if quantity > self.available:
            raise InsufficientStockError(
                f"only {self.available} of '{self._product_id}' available, "
                f"{quantity} requested"
            )
        self._reservations[order_id] = quantity

    def release(self, order_id: str) -> None:
        self._reservations.pop(order_id, None)

    def _identity(self) -> object:
        return self._product_id

    def _ensure_reserved_within_on_hand(self) -> None:
        if self._on_hand < 0 or self.reserved > self._on_hand:
            raise BusinessRuleError(
                f"reserved stock of '{self._product_id}' cannot exceed stock on hand"
            )
