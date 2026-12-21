from decimal import Decimal

import pytest
from httpx2 import HTTPStatusError

from api.inventory.schemas import RestockRequest, StockItemResponse
from api.orders.schemas import (
    CreateOrderRequest,
    OrderItemRequest,
    OrderItemResponse,
    OrderResponse,
)
from domain.ordering import OrderStatus
from e2e.client import ApiClient
from e2e.data import GADGET, HOME, JAN, NEW_HOME, WIDGET
from infrastructure import InMemoryEmailSender


def test_order_goes_from_draft_with_discount_to_approval(
    api: ApiClient, emails: InMemoryEmailSender
) -> None:
    # Register a customer
    customer = api.register_customer(JAN)

    # Add products to the catalog
    api.create_product(WIDGET)
    api.create_product(GADGET)

    # Put products in stock
    api.restock_product("widget", RestockRequest(quantity=5))
    api.restock_product("gadget", RestockRequest(quantity=5))

    # Create an order below the discount threshold
    order = api.create_order(
        CreateOrderRequest(
            customer_id=customer.customer_id,
            items=[OrderItemRequest(product_id="widget", quantity=2)],
        )
    )
    assert order.status == OrderStatus.DRAFT
    assert (order.subtotal, order.discount, order.total) == (
        Decimal("80.00"),
        Decimal("0.00"),
        Decimal("80.00"),
    )

    # Add a product that crosses the discount threshold
    order = api.add_order_item(order.order_id, OrderItemRequest(product_id="gadget"))
    assert (order.subtotal, order.discount, order.total) == (
        Decimal("105.00"),
        Decimal("10.50"),
        Decimal("94.50"),
    )

    # Submit the order
    order = api.submit_order(order.order_id)
    assert order.status == OrderStatus.SUBMITTED

    # Check that the ordered products are reserved
    assert api.get_stock_item("widget") == StockItemResponse(
        product_id="widget", on_hand=5, reserved=2, available=3
    )

    # Try to change the submitted order
    with pytest.raises(HTTPStatusError) as error:
        api.add_order_item(order.order_id, OrderItemRequest(product_id="widget"))
    assert error.value.response.json() == {
        "detail": "order cannot be modified while status is 'submitted'"
    }

    # Approve the order
    api.approve_order(order.order_id)

    # Check the approved order
    assert api.get_order(order.order_id) == OrderResponse(
        order_id=order.order_id,
        customer_id=customer.customer_id,
        status=OrderStatus.APPROVED,
        currency="USD",
        subtotal=Decimal("105.00"),
        discount=Decimal("10.50"),
        total=Decimal("94.50"),
        items=[
            OrderItemResponse(
                product_id="widget",
                product_name="Widget",
                manufacturer_id="acme",
                manufacturer_name="Acme Ltd.",
                quantity=2,
                missing_quantity=0,
                unit_price=Decimal("40.00"),
                currency="USD",
                total=Decimal("80.00"),
            ),
            OrderItemResponse(
                product_id="gadget",
                product_name="Gadget",
                manufacturer_id="acme",
                manufacturer_name="Acme Ltd.",
                quantity=1,
                missing_quantity=0,
                unit_price=Decimal("25.00"),
                currency="USD",
                total=Decimal("25.00"),
            ),
        ],
        shipping_address=HOME,
    )

    # Check the emails sent to the customer
    assert [(email.to.value, email.subject) for email in emails.sent] == [
        ("jan@example.com", f"Order {order.order_id} received"),
        ("jan@example.com", f"Order {order.order_id} approved"),
    ]


def test_order_with_part_of_the_stock_reserves_it_and_shows_what_is_missing(
    api: ApiClient,
) -> None:
    # Register a customer
    customer = api.register_customer(JAN)

    # Add products to the catalog and put only one widget in stock
    api.create_product(WIDGET)
    api.create_product(GADGET)
    api.restock_product("widget", RestockRequest(quantity=1))
    api.restock_product("gadget", RestockRequest(quantity=5))

    # Order more widgets than are in stock
    order = api.create_order(
        CreateOrderRequest(
            customer_id=customer.customer_id,
            items=[
                OrderItemRequest(product_id="gadget", quantity=1),
                OrderItemRequest(product_id="widget", quantity=2),
            ],
        )
    )
    api.submit_order(order.order_id)

    # Check that the order stays submitted and shows the missing widget
    order = api.get_order(order.order_id)
    assert order.status == OrderStatus.SUBMITTED
    assert {item.product_id: item.missing_quantity for item in order.items} == {
        "gadget": 0,
        "widget": 1,
    }

    # Check that everything in stock was reserved
    assert api.get_stock_item("widget") == StockItemResponse(
        product_id="widget", on_hand=1, reserved=1, available=0
    )
    assert api.get_stock_item("gadget").reserved == 1

    # Cancel the order
    api.cancel_order(order.order_id)

    # Check that the reserved stock is available again
    assert api.get_stock_item("widget").available == 1
    assert api.get_stock_item("gadget").available == 5


def test_order_for_sold_out_product_is_cancelled(
    api: ApiClient, emails: InMemoryEmailSender
) -> None:
    # Register a customer
    customer = api.register_customer(JAN)

    # Add a product and put one in stock
    api.create_product(WIDGET)
    api.restock_product("widget", RestockRequest(quantity=1))

    # Buy the last widget
    first_order = api.create_order(
        CreateOrderRequest(
            customer_id=customer.customer_id,
            items=[OrderItemRequest(product_id="widget")],
        )
    )
    api.submit_order(first_order.order_id)

    # Order a widget that is sold out
    second_order = api.create_order(
        CreateOrderRequest(
            customer_id=customer.customer_id,
            items=[OrderItemRequest(product_id="widget")],
        )
    )
    api.submit_order(second_order.order_id)

    # Check that only the second order was cancelled
    assert api.get_order(first_order.order_id).status == OrderStatus.SUBMITTED
    assert api.get_order(second_order.order_id).status == OrderStatus.CANCELLED
    assert api.get_stock_item("widget").reserved == 1

    # Check that the second order got only a cancellation email
    assert [email.subject for email in emails.sent] == [
        f"Order {first_order.order_id} received",
        f"Order {second_order.order_id} cancelled",
    ]


def test_order_keeps_the_shipping_address_it_was_submitted_with(
    api: ApiClient,
) -> None:
    # Register a customer and add a product in stock
    customer = api.register_customer(JAN)
    api.create_product(WIDGET)
    api.restock_product("widget", RestockRequest(quantity=5))

    # Submit an order
    order = api.create_order(
        CreateOrderRequest(
            customer_id=customer.customer_id,
            items=[OrderItemRequest(product_id="widget")],
        )
    )
    order = api.submit_order(order.order_id)
    assert order.shipping_address == HOME

    # Move the customer to a new address
    api.change_customer_shipping_address(customer.customer_id, NEW_HOME)

    # Check that the submitted order still ships to the old address
    assert api.get_order(order.order_id).shipping_address == HOME

    # Check that a new order ships to the new address
    new_order = api.create_order(
        CreateOrderRequest(
            customer_id=customer.customer_id,
            items=[OrderItemRequest(product_id="widget")],
        )
    )
    assert api.submit_order(new_order.order_id).shipping_address == NEW_HOME


def test_blocked_customer_can_submit_orders_again_after_unblocking(
    api: ApiClient,
) -> None:
    # Register a customer and add a product in stock
    customer = api.register_customer(JAN)
    api.create_product(WIDGET)
    api.restock_product("widget", RestockRequest(quantity=5))

    # Block the customer with an order in the cart
    order = api.create_order(
        CreateOrderRequest(
            customer_id=customer.customer_id,
            items=[OrderItemRequest(product_id="widget")],
        )
    )
    api.block_customer(customer.customer_id)

    # Try to submit the order
    with pytest.raises(HTTPStatusError) as error:
        api.submit_order(order.order_id)
    assert error.value.response.json() == {
        "detail": f"customer '{customer.customer_id}' is blocked "
        "and cannot place orders"
    }
    assert api.get_stock_item("widget").reserved == 0

    # Unblock the customer and submit the order
    api.unblock_customer(customer.customer_id)
    order = api.submit_order(order.order_id)

    # Check that the order was submitted and the stock reserved
    assert order.status == OrderStatus.SUBMITTED
    assert api.get_stock_item("widget").reserved == 1
