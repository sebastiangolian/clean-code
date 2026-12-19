from fastapi import FastAPI

from api.errors import register_error_handlers
from api.orders.router import create_order_router
from api.products.router import create_product_router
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
    if products is None:
        products = InMemoryProductRepository()
    if orders is None:
        orders = InMemoryOrderRepository()
    product_service = ProductService(products)
    order_service = OrderService(orders, products)

    app = FastAPI(title="clean-code")
    app.include_router(create_product_router(product_service))
    app.include_router(create_order_router(order_service))
    register_error_handlers(app)
    return app
