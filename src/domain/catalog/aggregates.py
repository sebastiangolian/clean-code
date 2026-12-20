from dataclasses import dataclass

from domain.catalog.value_objects import Manufacturer
from domain.shared import AggregateRoot, Money
from domain.shared.validation import require_text


@dataclass(frozen=True, eq=False, slots=True)
class Product(AggregateRoot):
    id: str
    name: str
    manufacturer: Manufacturer
    unit_price: Money

    def __post_init__(self) -> None:
        require_text(self.id, "product id")
        require_text(self.name, "product name")

    def _identity(self) -> object:
        return self.id
