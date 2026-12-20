from dataclasses import dataclass

from domain.shared.validation import require_positive_quantity, require_text


@dataclass(frozen=True, slots=True)
class StockRequest:
    product_id: str
    quantity: int

    def __post_init__(self) -> None:
        require_text(self.product_id, "product id")
        require_positive_quantity(self.quantity)
