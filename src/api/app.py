import logging
from collections.abc import Iterable
from decimal import Decimal

from fastapi import FastAPI

from api.error_handlers import register_error_handlers
from api.orders.router import create_order_router
from api.products.router import create_product_router
from application import EventPublisher, OrderService, ProductService
from domain.catalog import ProductRepository
from domain.ordering import (
    DiscountRule,
    MinimumSubtotal,
    OrderRepository,
    PercentageDiscount,
    PricingService,
)
from domain.shared import DomainEvent, Money
from infrastructure import (
    InMemoryEventBus,
    InMemoryOrderRepository,
    InMemoryProductRepository,
)

logger = logging.getLogger(__name__)

DEFAULT_DISCOUNTS = (
    PercentageDiscount(
        percent=Decimal("10"),
        applies_to=MinimumSubtotal(Money(amount=Decimal("100"), currency="USD")),
    ),
)


def create_app(
    products: ProductRepository | None = None,
    orders: OrderRepository | None = None,
    events: EventPublisher | None = None,
    discounts: Iterable[DiscountRule] = DEFAULT_DISCOUNTS,
) -> FastAPI:
    if products is None:
        products = InMemoryProductRepository()
    if orders is None:
        orders = InMemoryOrderRepository()
    if events is None:
        events = _logging_event_bus()
    product_service = ProductService(products)
    order_service = OrderService(orders, products, events, PricingService(discounts))

    app = FastAPI(title="clean-code")
    app.include_router(create_product_router(product_service))
    app.include_router(create_order_router(order_service))
    register_error_handlers(app)
    return app


def _logging_event_bus() -> InMemoryEventBus:
    bus = InMemoryEventBus()
    bus.subscribe(DomainEvent, _log_event)
    return bus


def _log_event(event: DomainEvent) -> None:
    logger.info("domain event: %r", event)
