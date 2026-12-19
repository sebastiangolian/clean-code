"""Product entity and its commercial domain invariants."""

import re
from dataclasses import dataclass, field
from decimal import Decimal

from clean_code.domain.manufacturer import Manufacturer

_CURRENCY_PATTERN = re.compile(r"[A-Z]{3}", re.ASCII)


@dataclass(frozen=True, slots=True)
class Product:
    """A product entity associated with exactly one manufacturer.

    Product identity is its stable product ID. Commercial data uses Decimal
    and a normalized three-letter currency code. All fields are immutable.
    """

    product_id: str
    name: str = field(compare=False)
    manufacturer: Manufacturer = field(compare=False)
    unit_price: Decimal = field(compare=False)
    currency: str = field(compare=False)

    def __post_init__(self) -> None:
        """Validate and normalize product identity and commercial data."""
        if not isinstance(self.product_id, str):
            raise TypeError("product_id must be a string")
        if not isinstance(self.name, str):
            raise TypeError("name must be a string")
        if not isinstance(self.manufacturer, Manufacturer):
            raise TypeError("manufacturer must be a Manufacturer")
        if not isinstance(self.unit_price, Decimal):
            raise TypeError("unit_price must be a Decimal")
        if not isinstance(self.currency, str):
            raise TypeError("currency must be a string")

        product_id = self.product_id.strip()
        name = self.name.strip()
        currency = self.currency.strip().upper()

        if not product_id:
            raise ValueError("product_id must not be empty")
        if not name:
            raise ValueError("name must not be empty")
        if not self.unit_price.is_finite() or self.unit_price < 0:
            raise ValueError("unit_price must be a finite, non-negative amount")
        if _CURRENCY_PATTERN.fullmatch(currency) is None:
            raise ValueError("currency must be a three-letter currency code")

        object.__setattr__(self, "product_id", product_id)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "currency", currency)
