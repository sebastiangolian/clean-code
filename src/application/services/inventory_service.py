from collections.abc import Iterable

from application.errors import NotFoundError
from domain.inventory import StockItem, StockItemRepository, StockRequest


class InventoryService:
    def __init__(self, stock_items: StockItemRepository) -> None:
        self._stock_items = stock_items

    def get(self, product_id: str) -> StockItem:
        stock_item = self._stock_items.get(product_id)
        if stock_item is None:
            raise NotFoundError(f"no stock for product '{product_id}'")
        return stock_item

    def restock(self, product_id: str, quantity: int) -> StockItem:
        stock_item = self._stock_items.get(product_id) or StockItem(product_id)
        stock_item.restock(quantity)
        self._stock_items.save(stock_item)
        return stock_item

    def reserve(
        self, order_id: str, requests: Iterable[StockRequest]
    ) -> dict[str, int]:
        missing = {}
        for request in requests:
            stock_item = self._stock_items.get(request.product_id) or StockItem(
                request.product_id
            )
            reserved = stock_item.reserve(order_id, request.quantity)
            if reserved:
                self._stock_items.save(stock_item)
            if reserved < request.quantity:
                missing[request.product_id] = request.quantity - reserved
        return missing

    def release(self, order_id: str, product_ids: Iterable[str]) -> None:
        for product_id in product_ids:
            stock_item = self._stock_items.get(product_id)
            if stock_item is not None and order_id in stock_item.reservations:
                stock_item.release(order_id)
                self._stock_items.save(stock_item)
