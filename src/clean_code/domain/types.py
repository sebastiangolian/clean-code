from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field, StrictInt, StrictStr, StringConstraints

NonEmptyText = Annotated[StrictStr, Field(min_length=1)]
NormalizedNonEmptyText = Annotated[
    StrictStr, StringConstraints(strip_whitespace=True, min_length=1)
]
PositiveQuantity = Annotated[StrictInt, Field(gt=0)]
NonNegativeAmount = Annotated[
    Decimal,
    Field(strict=True, ge=Decimal("0"), allow_inf_nan=False),
]


def normalize_currency(value: object) -> object:
    if isinstance(value, str):
        return value.strip().upper()
    return value


CurrencyCode = Annotated[
    StrictStr,
    BeforeValidator(normalize_currency),
    Field(pattern=r"^[A-Z]{3}$"),
]
CurrencySnapshot = Annotated[StrictStr, Field(pattern=r"^[A-Z]{3}$")]
