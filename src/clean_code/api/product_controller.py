from fastapi import APIRouter, status

from clean_code.api.responses import ProductResponse
from clean_code.application import ProductService
from clean_code.validation import ProductInput


def create_product_router(service: ProductService) -> APIRouter:
    router = APIRouter(prefix="/products", tags=["products"])

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_product(request: ProductInput) -> ProductResponse:
        product = service.create(request.to_domain())
        return ProductResponse.from_domain(product)

    @router.get("/{product_id}")
    def get_product(product_id: str) -> ProductResponse:
        return ProductResponse.from_domain(service.get(product_id))

    return router
