from fastapi import APIRouter, status

from application import ProductService
from domain import Product
from validation import ProductInput


def create_product_router(service: ProductService) -> APIRouter:
    router = APIRouter(prefix="/products", tags=["products"])

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_product(request: ProductInput) -> Product:
        return service.create(request.to_domain())

    @router.get("/{product_id}")
    def get_product(product_id: str) -> Product:
        return service.get(product_id)

    return router
