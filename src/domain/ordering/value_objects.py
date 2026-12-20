from dataclasses import dataclass, replace
from enum import StrEnum

from domain.shared import BusinessRuleError, Money
from domain.shared.validation import require_positive_quantity, require_text


class OrderStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class ProductSnapshot:
    id: str
    name: str
    manufacturer_id: str
    manufacturer_name: str
    unit_price: Money

    def __post_init__(self) -> None:
        require_text(self.id, "product id")
        require_text(self.name, "product name")
        require_text(self.manufacturer_id, "manufacturer id")
        require_text(self.manufacturer_name, "manufacturer name")


@dataclass(frozen=True, slots=True)
class OrderItem:
    product: ProductSnapshot
    quantity: int

    def __post_init__(self) -> None:
        require_positive_quantity(self.quantity)

    def with_added_quantity(self, quantity: int) -> OrderItem:
        return replace(self, quantity=self.quantity + quantity)

    @property
    def total(self) -> Money:
        return self.product.unit_price * self.quantity


@dataclass(frozen=True, slots=True)
class PriceBreakdown:
    subtotal: Money
    discount: Money

    def __post_init__(self) -> None:
        if self.discount.currency != self.subtotal.currency:
            raise BusinessRuleError("a discount must use the subtotal's currency")
        if self.discount.amount > self.subtotal.amount:
            raise BusinessRuleError("a discount cannot exceed the subtotal")

    @property
    def total(self) -> Money:
        return self.subtotal - self.discount
