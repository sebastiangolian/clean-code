from fastapi import APIRouter, status

from application import ProductService
from domain import Product


def create_product_router(service: ProductService) -> APIRouter:
    router = APIRouter(prefix="/products", tags=["products"])

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_product(product: Product) -> Product:
        return service.create(product)

    @router.get("/{product_id}")
    def get_product(product_id: str) -> Product:
        return service.get(product_id)

    return router
