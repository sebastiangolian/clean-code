from decimal import Decimal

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

    def __init__(
        self,
        product_id: NonEmptyText,
        name: NonEmptyText,
        manufacturer: Manufacturer,
        unit_price: Decimal,
        currency: CurrencyCode,
    ) -> None:
        super().__init__(
            product_id=product_id,
            name=name,
            manufacturer=manufacturer,
            unit_price=unit_price,
            currency=currency,
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Product):
            return False
        return self.product_id == other.product_id

    def __hash__(self) -> int:
        return hash(self.product_id)
