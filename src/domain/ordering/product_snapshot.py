from dataclasses import dataclass

from domain.shared import Money
from domain.shared.validation import require_text


@dataclass(frozen=True, slots=True)
class ProductSnapshot:
    id: str
    name: str
    manufacturer_id: str
    manufacturer_name: str
    unit_price: Money

    def __post_init__(self) -> None:
        require_text(self.id, "product id")
        require_text(self.name, "product name")
        require_text(self.manufacturer_id, "manufacturer id")
        require_text(self.manufacturer_name, "manufacturer name")
