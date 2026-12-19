from pydantic import InstanceOf

from base import DomainModel, Entity
from domain.manufacturer import Manufacturer
from domain.types import (
    CurrencyCode,
    NonEmptyText,
    NonNegativeAmount,
)


class Product(Entity, DomainModel):
    product_id: NonEmptyText
    name: NonEmptyText
    manufacturer: InstanceOf[Manufacturer]
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    def _identity(self) -> object:
        return self.product_id
