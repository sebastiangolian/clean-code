from base import Entity, StrictModel
from domain.manufacturer import Manufacturer
from domain.money import Money
from domain.types import NonEmptyText


class Product(Entity, StrictModel):
    product_id: NonEmptyText
    name: NonEmptyText
    manufacturer: Manufacturer
    price: Money

    def _identity(self) -> object:
        return self.product_id
