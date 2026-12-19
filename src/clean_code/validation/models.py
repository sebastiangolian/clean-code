"""Pydantic models for validating application-boundary input.

These models describe and validate incoming data only. They deliberately do
not import domain classes; mapping validated values into domain objects belongs
to the application layer.
"""

from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StrictInt, StrictStr

NonEmptyString = Annotated[StrictStr, Field(min_length=1)]


def normalize_currency(value: object) -> str:
    """Normalize a currency input before validating its three-letter format."""
    if not isinstance(value, str):
        raise ValueError("currency must be a string")
    return value.strip().upper()


CurrencyCode = Annotated[
    StrictStr,
    BeforeValidator(normalize_currency),
    Field(pattern=r"^[A-Z]{3}$"),
]
NonNegativeAmount = Annotated[
    Decimal,
    Field(ge=Decimal("0"), allow_inf_nan=False),
]
PositiveQuantity = Annotated[StrictInt, Field(gt=0)]


class InputModel(BaseModel):
    """Common strict shape policy for external input models."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_default=True,
    )


class ManufacturerInput(InputModel):
    """Validated manufacturer data supplied to an application operation."""

    manufacturer_id: NonEmptyString
    name: NonEmptyString


class ProductInput(InputModel):
    """Validated product data, including its nested manufacturer."""

    product_id: NonEmptyString
    name: NonEmptyString
    manufacturer: ManufacturerInput
    unit_price: NonNegativeAmount
    currency: CurrencyCode


class OrderLineInput(InputModel):
    """Validated order-line snapshot supplied by an external caller."""

    product_id: NonEmptyString
    product_name: NonEmptyString
    manufacturer_id: NonEmptyString
    manufacturer_name: NonEmptyString
    quantity: PositiveQuantity
    unit_price: NonNegativeAmount
    currency: CurrencyCode


class OrderInput(InputModel):
    """Validated order creation payload.

    An empty lines collection is allowed because a draft order can be created
    before products are added.
    """

    order_id: NonEmptyString
    lines: list[OrderLineInput] = Field(default_factory=list)
