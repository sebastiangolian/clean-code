import logging
from collections.abc import Iterable

from attrs import frozen
from fastapi import FastAPI

from api.customers.router import create_customer_router
from api.error_handlers import register_error_handlers
from api.inventory.router import create_inventory_router
from api.orders.router import create_order_router
from api.products.router import create_product_router
from application import (
    CustomerService,
    EmailSender,
    EventHandler,
    EventPublisher,
    EventSubscriber,
    InventoryService,
    OrderEmails,
    OrderService,
    ProductService,
    StockReservationSaga,
)
from domain.catalog import ProductRepository
from domain.customers import CustomerRepository
from domain.inventory import StockItemRepository
from domain.ordering import (
    DEFAULT_DISCOUNTS,
    DiscountRule,
    OrderRepository,
    PricingService,
)
from domain.shared import DomainEvent
from infrastructure import (
    InMemoryCustomerRepository,
    InMemoryEventBus,
    InMemoryOrderRepository,
    InMemoryProductRepository,
    InMemoryStockItemRepository,
    LoggingEmailSender,
)

logger = logging.getLogger(__name__)


def create_app(
    products: ProductRepository | None = None,
    orders: OrderRepository | None = None,
    stock_items: StockItemRepository | None = None,
    customers: CustomerRepository | None = None,
    email_sender: EmailSender | None = None,
    discounts: Iterable[DiscountRule] = DEFAULT_DISCOUNTS,
) -> FastAPI:
    events = InMemoryEventBus()
    services = _create_services(
        products, orders, stock_items, customers, events, discounts
    )
    _subscribe_event_handlers(events, services, email_sender or LoggingEmailSender())
    return _create_http_app(services)


@frozen
class _Services:
    customers: CustomerService
    products: ProductService
    orders: OrderService
    inventory: InventoryService


def _create_services(
    products: ProductRepository | None,
    orders: OrderRepository | None,
    stock_items: StockItemRepository | None,
    customers: CustomerRepository | None,
    events: EventPublisher,
    discounts: Iterable[DiscountRule],
) -> _Services:
    if products is None:
        products = InMemoryProductRepository()
    if orders is None:
        orders = InMemoryOrderRepository()
    if stock_items is None:
        stock_items = InMemoryStockItemRepository()
    if customers is None:
        customers = InMemoryCustomerRepository()
    return _Services(
        customers=CustomerService(customers),
        products=ProductService(products),
        orders=OrderService(
            orders, products, customers, events, PricingService(discounts)
        ),
        inventory=InventoryService(stock_items),
    )


def _subscribe_event_handlers(
    events: EventSubscriber, services: _Services, email_sender: EmailSender
) -> None:
    events.subscribe(DomainEvent, _log_event)
    handlers: list[EventHandler] = [
        StockReservationSaga(services.orders, services.inventory),
        OrderEmails(services.orders, services.customers, email_sender),
    ]
    for handler in handlers:
        handler.subscribe_to(events)


def _create_http_app(services: _Services) -> FastAPI:
    app = FastAPI(title="clean-code")
    app.include_router(create_customer_router(services.customers))
    app.include_router(create_product_router(services.products))
    app.include_router(create_order_router(services.orders))
    app.include_router(create_inventory_router(services.inventory))
    register_error_handlers(app)
    return app


def _log_event(event: DomainEvent) -> None:
    logger.info(f"domain event: {event!r}")
