from base import Entity, StrictModel
from domain.manufacturer import Manufacturer
from domain.types import CurrencyCode, NonEmptyText, NonNegativeAmount


class Product(Entity, StrictModel):
    product_id: NonEmptyText
    name: NonEmptyText
    manufacturer: Manufacturer
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    def _identity(self) -> object:
        return self.product_id
