from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field

from clean_code.base import MutableDomainModel
from clean_code.domain.manufacturer import Manufacturer
from clean_code.domain.types import (
    CurrencyCode,
    NonEmptyText,
    PositiveQuantity,
)

NonEmptyString = NonEmptyText


def reject_binary_float(value: object) -> object:
    if isinstance(value, (float, bool)):
        raise ValueError("amount must be supplied as a decimal or integer value")
    return value


NonNegativeAmount = Annotated[
    Decimal,
    BeforeValidator(reject_binary_float),
    Field(
        ge=Decimal("0"),
        allow_inf_nan=False,
        description="Finite, non-negative monetary amount.",
    ),
]


class ProductInput(MutableDomainModel):
    product_id: NonEmptyString = Field(description="Stable product identifier.")
    name: NonEmptyString = Field(description="Non-empty product name.")
    manufacturer: Manufacturer = Field(
        description="Validated domain manufacturer associated with this product."
    )
    unit_price: NonNegativeAmount
    currency: CurrencyCode


class OrderLineInput(MutableDomainModel):
    product_id: NonEmptyString
    product_name: NonEmptyString
    manufacturer_id: NonEmptyString
    manufacturer_name: NonEmptyString
    quantity: PositiveQuantity
    unit_price: NonNegativeAmount
    currency: CurrencyCode


class OrderInput(MutableDomainModel):
    order_id: NonEmptyString = Field(description="Stable order identifier.")
    lines: list[OrderLineInput] = Field(
        default_factory=list,
        description="Optional initial order lines; defaults to an empty draft.",
    )
