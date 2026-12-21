from collections.abc import Callable

import pytest

from application import (
    CustomerService,
    InventoryService,
    OrderEmails,
    OrderService,
    RequestedItem,
    StockReservationSaga,
)
from domain.catalog import Product
from domain.customers import Email
from domain.ordering import PricingService
from infrastructure import (
    InMemoryCustomerRepository,
    InMemoryEmailSender,
    InMemoryEventBus,
    InMemoryOrderRepository,
    InMemoryProductRepository,
    InMemoryStockItemRepository,
)


@pytest.fixture
def emails() -> InMemoryEmailSender:
    return InMemoryEmailSender()


@pytest.fixture
def orders(
    make_product: Callable[..., Product],
    order_repository: InMemoryOrderRepository,
    customer_repository: InMemoryCustomerRepository,
    emails: InMemoryEmailSender,
) -> OrderService:
    products = InMemoryProductRepository()
    products.save(make_product("widget"))
    products.save(make_product("gadget"))
    inventory = InventoryService(InMemoryStockItemRepository())
    inventory.restock("widget", 5)
    events = InMemoryEventBus()
    orders = OrderService(
        order_repository, products, customer_repository, events, PricingService()
    )
    StockReservationSaga(orders, inventory).subscribe_to(events)
    OrderEmails(orders, CustomerService(customer_repository), emails).subscribe_to(
        events
    )
    return orders


def test_submitted_order_sends_a_confirmation(
    orders: OrderService, emails: InMemoryEmailSender
) -> None:
    order = orders.create("customer-1", [RequestedItem("widget", 2)])

    orders.submit(order.id)

    (email,) = emails.sent
    assert email.to == Email("jan@example.com")
    assert email.subject == "Order order-1 received"
    assert email.body == (
        "Thank you for your order order-1.\n"
        "\n"
        "2 x Widget\n"
        "\n"
        "Total: 5.00 USD\n"
        "Shipping to: Main Street 1, 12345 Springfield, US"
    )


def test_confirmation_lists_what_is_not_in_stock(
    orders: OrderService, emails: InMemoryEmailSender
) -> None:
    order = orders.create(
        "customer-1", [RequestedItem("widget", 6), RequestedItem("gadget", 1)]
    )

    orders.submit(order.id)

    (email,) = emails.sent
    assert "6 x Widget (1 not in stock)\n1 x Gadget (1 not in stock)" in email.body


def test_order_cancelled_for_lack_of_stock_sends_only_the_cancellation(
    orders: OrderService, emails: InMemoryEmailSender
) -> None:
    order = orders.create("customer-1", [RequestedItem("gadget", 1)])

    orders.submit(order.id)

    assert [email.subject for email in emails.sent] == ["Order order-1 cancelled"]


def test_approval_and_cancellation_of_submitted_orders_send_emails(
    orders: OrderService, emails: InMemoryEmailSender
) -> None:
    approved = orders.create("customer-1", [RequestedItem("widget", 1)])
    cancelled = orders.create("customer-1", [RequestedItem("widget", 1)])
    orders.submit(approved.id)
    orders.submit(cancelled.id)

    orders.approve(approved.id)
    orders.cancel(cancelled.id)

    assert [email.subject for email in emails.sent[2:]] == [
        "Order order-1 approved",
        "Order order-2 cancelled",
    ]


def test_cancelled_draft_sends_nothing(
    orders: OrderService, emails: InMemoryEmailSender
) -> None:
    order = orders.create("customer-1", [RequestedItem("widget", 1)])

    orders.cancel(order.id)

    assert emails.sent == []
