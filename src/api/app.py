import logging
from collections.abc import Iterable
from dataclasses import dataclass

from fastapi import FastAPI

from api.error_handlers import register_error_handlers
from api.inventory.router import create_inventory_router
from api.orders.router import create_order_router
from api.products.router import create_product_router
from application import (
    EventPublisher,
    EventSubscriber,
    InventoryService,
    OrderService,
    ProductService,
    StockReservationSaga,
)
from domain.catalog import ProductRepository
from domain.inventory import StockItemRepository
from domain.ordering import (
    DEFAULT_DISCOUNTS,
    DiscountRule,
    OrderRepository,
    PricingService,
)
from domain.shared import DomainEvent
from infrastructure import (
    InMemoryEventBus,
    InMemoryOrderRepository,
    InMemoryProductRepository,
    InMemoryStockItemRepository,
)

logger = logging.getLogger(__name__)


def create_app(
    products: ProductRepository | None = None,
    orders: OrderRepository | None = None,
    stock_items: StockItemRepository | None = None,
    discounts: Iterable[DiscountRule] = DEFAULT_DISCOUNTS,
) -> FastAPI:
    events = InMemoryEventBus()
    services = _create_services(products, orders, stock_items, events, discounts)
    _subscribe_event_handlers(events, services)
    return _create_http_app(services)


@dataclass(frozen=True, slots=True)
class _Services:
    products: ProductService
    orders: OrderService
    inventory: InventoryService


def _create_services(
    products: ProductRepository | None,
    orders: OrderRepository | None,
    stock_items: StockItemRepository | None,
    events: EventPublisher,
    discounts: Iterable[DiscountRule],
) -> _Services:
    if products is None:
        products = InMemoryProductRepository()
    if orders is None:
        orders = InMemoryOrderRepository()
    if stock_items is None:
        stock_items = InMemoryStockItemRepository()
    return _Services(
        products=ProductService(products),
        orders=OrderService(orders, products, events, PricingService(discounts)),
        inventory=InventoryService(stock_items),
    )


def _subscribe_event_handlers(events: EventSubscriber, services: _Services) -> None:
    events.subscribe(DomainEvent, _log_event)
    sagas = [StockReservationSaga(services.orders, services.inventory)]
    for saga in sagas:
        saga.subscribe_to(events)


def _create_http_app(services: _Services) -> FastAPI:
    app = FastAPI(title="clean-code")
    app.include_router(create_product_router(services.products))
    app.include_router(create_order_router(services.orders))
    app.include_router(create_inventory_router(services.inventory))
    register_error_handlers(app)
    return app


def _log_event(event: DomainEvent) -> None:
    logger.info("domain event: %r", event)
