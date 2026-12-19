from decimal import Decimal
from typing import TYPE_CHECKING

from pydantic import InstanceOf

from clean_code.base import DomainModel
from clean_code.domain.manufacturer import Manufacturer
from clean_code.domain.types import (
    CurrencyCode,
    NonEmptyText,
    NonNegativeAmount,
)


class Product(DomainModel):
    product_id: NonEmptyText
    name: NonEmptyText
    manufacturer: InstanceOf[Manufacturer]
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    if TYPE_CHECKING:

        def __init__(
            self,
            product_id: NonEmptyText,
            name: NonEmptyText,
            manufacturer: Manufacturer,
            unit_price: Decimal,
            currency: CurrencyCode,
        ) -> None: ...

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Product):
            return False
        return self.product_id == other.product_id

    def __hash__(self) -> int:
        return hash(self.product_id)
