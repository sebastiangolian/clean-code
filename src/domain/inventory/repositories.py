from typing import Protocol

from domain.inventory.aggregates import StockItem


class StockItemRepository(Protocol):
    def get(self, product_id: str) -> StockItem | None: ...

    def save(self, stock_item: StockItem) -> None: ...
