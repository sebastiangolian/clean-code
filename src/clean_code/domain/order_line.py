"""Immutable order line value object."""

from dataclasses import dataclass
from decimal import Decimal

from clean_code.domain.product import Product


@dataclass(frozen=True, slots=True)
class OrderLine:
    """A commercial snapshot of one product within an order."""

    product_id: str
    product_name: str
    manufacturer_id: str
    manufacturer_name: str
    quantity: int
    unit_price: Decimal
    currency: str

    def __post_init__(self) -> None:
        """Ensure the line contains a valid product snapshot and quantity."""
        for field_name in (
            "product_id",
            "product_name",
            "manufacturer_id",
            "manufacturer_name",
            "currency",
        ):
            value = getattr(self, field_name)
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            normalized = value.strip()
            if not normalized:
                raise ValueError(f"{field_name} must not be empty")
            object.__setattr__(self, field_name, normalized)

        if not isinstance(self.quantity, int) or isinstance(self.quantity, bool):
            raise TypeError("quantity must be an integer")
        if self.quantity <= 0:
            raise ValueError("quantity must be greater than zero")
        if not isinstance(self.unit_price, Decimal):
            raise TypeError("unit_price must be a Decimal")
        if not self.unit_price.is_finite() or self.unit_price < 0:
            raise ValueError("unit_price must be a finite, non-negative amount")
        if (
            len(self.currency) != 3
            or not self.currency.isascii()
            or not self.currency.isalpha()
            or not self.currency.isupper()
        ):
            raise ValueError("currency must be a normalized three-letter code")

    @classmethod
    def from_product(cls, product: Product, quantity: int = 1) -> OrderLine:
        """Create a line by capturing the product's current commercial data."""
        if not isinstance(product, Product):
            raise TypeError("product must be a Product")
        return cls(
            product_id=product.product_id,
            product_name=product.name,
            manufacturer_id=product.manufacturer.manufacturer_id,
            manufacturer_name=product.manufacturer.name,
            quantity=quantity,
            unit_price=product.unit_price,
            currency=product.currency,
        )

    def with_added_quantity(self, quantity: int) -> OrderLine:
        """Return a new line with an increased quantity."""
        if not isinstance(quantity, int) or isinstance(quantity, bool):
            raise TypeError("quantity must be an integer")
        if quantity <= 0:
            raise ValueError("quantity must be greater than zero")
        return OrderLine(
            product_id=self.product_id,
            product_name=self.product_name,
            manufacturer_id=self.manufacturer_id,
            manufacturer_name=self.manufacturer_name,
            quantity=self.quantity + quantity,
            unit_price=self.unit_price,
            currency=self.currency,
        )

    def has_same_product_snapshot(self, other: OrderLine) -> bool:
        """Compare product and commercial snapshot fields, excluding quantity."""
        return (
            self.product_id == other.product_id
            and self.product_name == other.product_name
            and self.manufacturer_id == other.manufacturer_id
            and self.manufacturer_name == other.manufacturer_name
            and self.unit_price == other.unit_price
            and self.currency == other.currency
        )

    @property
    def total(self) -> Decimal:
        """Return the line total without floating-point arithmetic."""
        return self.unit_price * self.quantity
