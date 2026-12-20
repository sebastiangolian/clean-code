from attrs import field, frozen

from domain.shared.validation import non_empty_text, positive_quantity


@frozen
class StockRequest:
    product_id: str = field(validator=non_empty_text("product id"))
    quantity: int = field(validator=positive_quantity)
