from attrs import field, frozen

from domain.catalog.value_objects import Manufacturer
from domain.shared import AggregateRoot, Money
from domain.shared.validation import non_empty_text


@frozen(eq=False)
class Product(AggregateRoot):
    id: str = field(validator=non_empty_text("product id"))
    name: str = field(validator=non_empty_text("product name"))
    manufacturer: Manufacturer
    unit_price: Money

    def _identity(self) -> object:
        return self.id
