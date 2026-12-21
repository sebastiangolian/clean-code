from decimal import Decimal
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictInt,
    StrictStr,
)

_CENT = Decimal("0.01")


class StrictModel(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )


def _reject_float_or_bool(value: object) -> object:
    if isinstance(value, (float, bool)):
        raise ValueError("amount must be a decimal, not a float or bool")
    return value


def _to_cents(value: Decimal) -> Decimal:
    return value.quantize(_CENT)


def _strip_and_uppercase(value: object) -> object:
    return value.strip().upper() if isinstance(value, str) else value


NonEmptyText = Annotated[StrictStr, Field(min_length=1)]
PositiveQuantity = Annotated[StrictInt, Field(gt=0)]
NonNegativeAmount = Annotated[
    Decimal,
    BeforeValidator(_reject_float_or_bool),
    Field(ge=Decimal("0"), allow_inf_nan=False, decimal_places=2),
]
MoneyAmount = Annotated[Decimal, AfterValidator(_to_cents)]
CurrencyCode = Annotated[
    StrictStr,
    BeforeValidator(_strip_and_uppercase),
    Field(pattern=r"^[A-Z]{3}$"),
]
CountryCode = Annotated[
    StrictStr,
    BeforeValidator(_strip_and_uppercase),
    Field(pattern=r"^[A-Z]{2}$"),
]
