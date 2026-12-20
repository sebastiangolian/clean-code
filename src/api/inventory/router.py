from fastapi import APIRouter

from api.inventory.schemas import RestockRequest, StockItemResponse
from application import InventoryService


def create_inventory_router(service: InventoryService) -> APIRouter:
    router = APIRouter(prefix="/inventory", tags=["inventory"])

    @router.get("/{product_id}")
    def get_stock_item(product_id: str) -> StockItemResponse:
        return StockItemResponse.from_domain(service.get(product_id))

    @router.post("/{product_id}/restock")
    def restock_product(product_id: str, request: RestockRequest) -> StockItemResponse:
        return StockItemResponse.from_domain(
            service.restock(product_id, request.quantity)
        )

    return router
