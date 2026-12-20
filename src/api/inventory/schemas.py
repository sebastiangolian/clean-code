from api.fields import PositiveQuantity, StrictModel
from domain.inventory import StockItem


class RestockRequest(StrictModel):
    quantity: PositiveQuantity


class StockItemResponse(StrictModel):
    product_id: str
    on_hand: int
    reserved: int
    available: int

    @classmethod
    def from_domain(cls, stock_item: StockItem) -> StockItemResponse:
        return cls(
            product_id=stock_item.product_id,
            on_hand=stock_item.on_hand,
            reserved=stock_item.reserved,
            available=stock_item.available,
        )
