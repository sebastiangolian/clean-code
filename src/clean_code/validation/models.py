"""Typed Pydantic request models for the application boundary.

The models validate and normalize external data. They intentionally have no
imports from the domain layer; application services map them to domain objects.
"""

from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictInt,
    StrictStr,
)

NonEmptyString = Annotated[
    StrictStr,
    Field(
        min_length=1,
        description="Required text; surrounding whitespace is removed.",
    ),
]


def normalize_currency(value: object) -> str:
    """Normalize currency text and reject values that are not strings."""
    if not isinstance(value, str):
        raise ValueError("currency must be a string")
    return value.strip().upper()


def reject_binary_float(value: object) -> object:
    """Require decimal-safe input rather than a binary floating-point amount."""
    if isinstance(value, (float, bool)):
        raise ValueError("amount must be supplied as a decimal or integer value")
    return value


CurrencyCode = Annotated[
    StrictStr,
    BeforeValidator(normalize_currency),
    Field(pattern=r"^[A-Z]{3}$", description="Three-letter uppercase currency code."),
]
NonNegativeAmount = Annotated[
    Decimal,
    BeforeValidator(reject_binary_float),
    Field(
        ge=Decimal("0"),
        allow_inf_nan=False,
        description="Finite, non-negative monetary amount.",
    ),
]
PositiveQuantity = Annotated[
    StrictInt,
    Field(gt=0, description="Positive whole-number quantity."),
]


class InputModel(BaseModel):
    """Shared policy for untrusted application input."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_default=True,
    )


class ManufacturerInput(InputModel):
    """Manufacturer identity and required display name."""

    manufacturer_id: NonEmptyString = Field(
        description="Stable manufacturer identifier."
    )
    name: NonEmptyString = Field(description="Non-empty manufacturer name.")


class ProductInput(InputModel):
    """Product data with a required nested manufacturer and price."""

    product_id: NonEmptyString = Field(description="Stable product identifier.")
    name: NonEmptyString = Field(description="Non-empty product name.")
    manufacturer: ManufacturerInput = Field(
        description="Manufacturer associated with this product."
    )
    unit_price: NonNegativeAmount
    currency: CurrencyCode


class OrderLineInput(InputModel):
    """Required product/manufacturer snapshot and quantity for an order line."""

    product_id: NonEmptyString
    product_name: NonEmptyString
    manufacturer_id: NonEmptyString
    manufacturer_name: NonEmptyString
    quantity: PositiveQuantity
    unit_price: NonNegativeAmount
    currency: CurrencyCode


class OrderInput(InputModel):
    """Order creation data.

    Lines are optional at creation time: an order may start as an empty draft.
    When supplied, every line must satisfy the complete order-line contract.
    """

    order_id: NonEmptyString = Field(description="Stable order identifier.")
    lines: list[OrderLineInput] = Field(
        default_factory=list,
        description="Optional initial order lines; defaults to an empty draft.",
    )
