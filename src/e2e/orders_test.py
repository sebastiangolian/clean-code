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
from e2e.conftest import GADGET, WIDGET


def test_order_goes_from_draft_with_discount_to_approval(api: ApiClient) -> None:
    # Add products to the catalog
    api.create_product(WIDGET)
    api.create_product(GADGET)

    # Put products in stock
    api.restock_product("widget", RestockRequest(quantity=5))
    api.restock_product("gadget", RestockRequest(quantity=5))

    # Create an order below the discount threshold
    order = api.create_order(
        CreateOrderRequest(items=[OrderItemRequest(product_id="widget", quantity=2)])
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
                unit_price=Decimal("25.00"),
                currency="USD",
                total=Decimal("25.00"),
            ),
        ],
    )


def test_order_without_enough_stock_is_cancelled_without_reservations(
    api: ApiClient,
) -> None:
    # Add products to the catalog and put only one widget in stock
    api.create_product(WIDGET)
    api.create_product(GADGET)
    api.restock_product("widget", RestockRequest(quantity=1))
    api.restock_product("gadget", RestockRequest(quantity=5))

    # Order more widgets than are in stock
    order = api.create_order(
        CreateOrderRequest(
            items=[
                OrderItemRequest(product_id="gadget", quantity=1),
                OrderItemRequest(product_id="widget", quantity=2),
            ]
        )
    )
    api.submit_order(order.order_id)

    # Check that the order was cancelled
    assert api.get_order(order.order_id).status == OrderStatus.CANCELLED

    # Check that no stock stayed reserved
    assert api.get_stock_item("gadget").reserved == 0
    assert api.get_stock_item("widget").reserved == 0
