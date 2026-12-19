from dataclasses import dataclass

from base import Entity
from domain.catalog.manufacturer import Manufacturer
from domain.shared import Money
from domain.shared.validation import require_text


@dataclass(frozen=True, eq=False, slots=True)
class Product(Entity):
    id: str
    name: str
    manufacturer: Manufacturer
    price: Money

    def __post_init__(self) -> None:
        require_text(self.id, "product id")
        require_text(self.name, "product name")

    def _identity(self) -> object:
        return self.id
