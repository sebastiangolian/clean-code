from enum import StrEnum

from attrs import evolve, field, frozen

from domain.shared import BusinessRuleError, Money
from domain.shared.validation import non_empty_text, positive_quantity


class OrderStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    CANCELLED = "cancelled"


@frozen
class ProductSnapshot:
    id: str = field(validator=non_empty_text("product id"))
    name: str = field(validator=non_empty_text("product name"))
    manufacturer_id: str = field(validator=non_empty_text("manufacturer id"))
    manufacturer_name: str = field(validator=non_empty_text("manufacturer name"))
    unit_price: Money


@frozen
class OrderItem:
    product: ProductSnapshot
    quantity: int = field(validator=positive_quantity)
    missing_quantity: int = 0

    def __attrs_post_init__(self) -> None:
        if not 0 <= self.missing_quantity <= self.quantity:
            raise BusinessRuleError(
                "missing quantity must be between 0 and the ordered quantity"
            )

    def with_added_quantity(self, quantity: int) -> OrderItem:
        return evolve(self, quantity=self.quantity + quantity)

    def with_missing_quantity(self, quantity: int) -> OrderItem:
        return evolve(self, missing_quantity=quantity)

    @property
    def total(self) -> Money:
        return self.product.unit_price * self.quantity


@frozen
class PriceBreakdown:
    subtotal: Money
    discount: Money

    def __attrs_post_init__(self) -> None:
        if self.discount.currency != self.subtotal.currency:
            raise BusinessRuleError("a discount must use the subtotal's currency")
        if self.discount.amount > self.subtotal.amount:
            raise BusinessRuleError("a discount cannot exceed the subtotal")

    @property
    def total(self) -> Money:
        return self.subtotal - self.discount
