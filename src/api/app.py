from fastapi import FastAPI

from api.error_handlers import register_error_handlers
from api.order_controller import create_order_router
from api.product_controller import create_product_router
from application import (
    OrderRepository,
    OrderService,
    ProductRepository,
    ProductService,
)
from infrastructure import (
    InMemoryOrderRepository,
    InMemoryProductRepository,
)


def create_app(
    products: ProductRepository | None = None,
    orders: OrderRepository | None = None,
) -> FastAPI:
    product_service = ProductService(
        InMemoryProductRepository() if products is None else products
    )
    order_service = OrderService(
        InMemoryOrderRepository() if orders is None else orders, product_service
    )

    app = FastAPI(title="clean-code")
    app.include_router(create_product_router(product_service))
    app.include_router(create_order_router(order_service))
    register_error_handlers(app)
    return app
