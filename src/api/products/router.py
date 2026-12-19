from fastapi import APIRouter, status

from api.products.schemas import CreateProductRequest, ProductResponse
from application import ProductService


def create_product_router(service: ProductService) -> APIRouter:
    router = APIRouter(prefix="/products", tags=["products"])

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_product(request: CreateProductRequest) -> ProductResponse:
        return ProductResponse.from_domain(service.create(request.to_domain()))

    @router.get("/{product_id}")
    def get_product(product_id: str) -> ProductResponse:
        return ProductResponse.from_domain(service.get(product_id))

    return router
