from collections.abc import Callable
from decimal import Decimal
from typing import Any, cast

import pytest
from pydantic import ValidationError

from domain import (
    BusinessRuleError,
    InvalidOrderStateError,
    Manufacturer,
    Order,
    OrderStatus,
    Product,
)

ACME = Manufacturer(manufacturer_id="acme", name="Acme Ltd.")


def make_product(
    product_id: str = "widget",
    price: str = "10.25",
    currency: str = "USD",
    name: str = "Widget",
) -> Product:
    return Product(
        product_id=product_id,
        name=name,
        manufacturer=ACME,
        unit_price=Decimal(price),
        currency=currency,
    )


def draft_with_widget() -> Order:
    order = Order(order_id="order-1")
    order.add_product(make_product())
    return order


def test_new_order_is_empty_draft() -> None:
    order = Order(order_id="order-1")

    assert order.status is OrderStatus.DRAFT
    assert order.lines == ()
    assert order.currency is None
    assert order.total == Decimal("0")


def test_add_product_merges_same_product_and_calculates_total() -> None:
    order = Order(order_id="order-1")

    order.add_product(make_product(), 2)
    order.add_product(make_product("gadget", "2.50"))
    order.add_product(make_product(), 1)

    assert [(line.product_id, line.quantity) for line in order.lines] == [
        ("widget", 3),
        ("gadget", 1),
    ]
    assert order.currency == "USD"
    assert order.total == Decimal("33.25")


def test_order_rejects_mixed_currencies() -> None:
    with pytest.raises(BusinessRuleError, match="same currency"):
        draft_with_widget().add_product(make_product("euro", currency="EUR"))


def test_order_rejects_conflicting_product_snapshot() -> None:
    with pytest.raises(BusinessRuleError, match="conflicting"):
        draft_with_widget().add_product(make_product(name="Renamed"))


@pytest.mark.parametrize("quantity", [0, -1])
def test_order_rejects_non_positive_quantity(quantity: int) -> None:
    with pytest.raises(ValidationError):
        Order(order_id="order-1").add_product(make_product(), quantity)


def test_remove_product_reports_whether_line_existed() -> None:
    order = draft_with_widget()

    assert order.remove_product("missing") is False
    assert order.remove_product("widget") is True
    assert order.lines == ()


def test_order_can_be_submitted_and_approved() -> None:
    order = draft_with_widget()

    statuses = []
    for transition in (Order.submit, Order.approve):
        transition(order)
        statuses.append(order.status)

    assert statuses == [OrderStatus.SUBMITTED, OrderStatus.APPROVED]


@pytest.mark.parametrize("prepare", [lambda order: None, Order.submit])
def test_draft_and_submitted_orders_can_be_cancelled(
    prepare: Callable[[Order], object],
) -> None:
    order = draft_with_widget()
    prepare(order)

    order.cancel()

    assert order.status is OrderStatus.CANCELLED


def test_empty_order_cannot_be_submitted() -> None:
    with pytest.raises(InvalidOrderStateError, match="empty"):
        Order(order_id="order-1").submit()


@pytest.mark.parametrize(
    ("steps", "operation"),
    [
        ([], Order.approve),
        ([Order.submit], Order.submit),
        ([Order.submit], lambda order: order.add_product(make_product())),
        ([Order.submit], lambda order: order.remove_product("widget")),
        ([Order.submit, Order.approve], Order.cancel),
        ([Order.cancel], Order.cancel),
    ],
)
def test_operation_not_allowed_in_current_state(
    steps: list[Callable[[Order], object]],
    operation: Callable[[Order], object],
) -> None:
    order = draft_with_widget()
    for step in steps:
        step(order)

    with pytest.raises(InvalidOrderStateError):
        operation(order)


def test_order_id_cannot_be_changed() -> None:
    with pytest.raises(ValidationError):
        cast(Any, Order(order_id="order-1")).order_id = "order-2"


def test_order_identity_is_based_on_order_id() -> None:
    assert draft_with_widget() == Order(order_id="order-1")


def test_restore_rebuilds_saved_state() -> None:
    lines = draft_with_widget().lines

    order = Order.restore("order-1", OrderStatus.SUBMITTED, lines)

    assert order.status is OrderStatus.SUBMITTED
    assert order.lines == lines
    with pytest.raises(InvalidOrderStateError):
        order.add_product(make_product())


def test_restore_enforces_order_rules() -> None:
    euro_order = Order(order_id="euro")
    euro_order.add_product(make_product("euro", currency="EUR"))
    lines = [*draft_with_widget().lines, *euro_order.lines]

    with pytest.raises(BusinessRuleError, match="same currency"):
        Order.restore("order-1", OrderStatus.DRAFT, lines)
