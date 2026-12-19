from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field, InstanceOf, StrictStr

from clean_code.base import DomainModel
from clean_code.domain.manufacturer import Manufacturer


def require_decimal(value: object) -> Decimal:
    if not isinstance(value, Decimal):
        raise ValueError("unit_price must be a Decimal")
    return value


def normalize_currency(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("currency must be a string")
    return value.strip().upper()


NonEmptyText = Annotated[StrictStr, Field(min_length=1)]
CurrencyCode = Annotated[
    StrictStr,
    BeforeValidator(normalize_currency),
    Field(pattern=r"^[A-Z]{3}$"),
]
NonNegativeAmount = Annotated[
    Decimal,
    BeforeValidator(require_decimal),
    Field(ge=Decimal("0"), allow_inf_nan=False),
]


class Product(DomainModel):
    product_id: NonEmptyText
    name: NonEmptyText
    manufacturer: InstanceOf[Manufacturer]
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Product):
            return NotImplemented
        return self.product_id == other.product_id

    def __hash__(self) -> int:
        return hash(self.product_id)
