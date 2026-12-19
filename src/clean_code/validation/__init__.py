"""Input validation boundary and explicit domain mappings.

Pydantic request models and mapping functions live outside the domain package;
the domain remains independent of Pydantic and owns its business invariants.
"""

from clean_code.validation.mapping import (
    manufacturer_from_domain,
    manufacturer_to_domain,
    order_from_domain,
    order_line_from_domain,
    order_line_to_domain,
    order_to_domain,
    product_from_domain,
    product_to_domain,
)
from clean_code.validation.models import (
    CurrencyCode,
    InputModel,
    ManufacturerInput,
    NonEmptyString,
    NonNegativeAmount,
    OrderInput,
    OrderLineInput,
    PositiveQuantity,
    ProductInput,
)

__all__ = [
    "CurrencyCode",
    "InputModel",
    "ManufacturerInput",
    "NonEmptyString",
    "NonNegativeAmount",
    "OrderInput",
    "OrderLineInput",
    "PositiveQuantity",
    "ProductInput",
    "manufacturer_from_domain",
    "manufacturer_to_domain",
    "order_from_domain",
    "order_line_from_domain",
    "order_line_to_domain",
    "order_to_domain",
    "product_from_domain",
    "product_to_domain",
]
