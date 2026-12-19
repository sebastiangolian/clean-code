from base import Entity, StrictModel
from domain.catalog.manufacturer import Manufacturer
from domain.shared.money import Money
from domain.shared.types import NonEmptyText


class Product(Entity, StrictModel):
    id: NonEmptyText
    name: NonEmptyText
    manufacturer: Manufacturer
    price: Money

    def _identity(self) -> object:
        return self.id
