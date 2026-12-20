from fastapi import APIRouter

from api.inventory.schemas import RestockRequest, StockResponse
from application import InventoryService


def create_inventory_router(service: InventoryService) -> APIRouter:
    router = APIRouter(prefix="/inventory", tags=["inventory"])

    @router.get("/{product_id}")
    def get_stock(product_id: str) -> StockResponse:
        return StockResponse.from_domain(service.get(product_id))

    @router.post("/{product_id}/restock")
    def restock(product_id: str, request: RestockRequest) -> StockResponse:
        return StockResponse.from_domain(service.restock(product_id, request.quantity))

    return router
