from collections.abc import Callable
from decimal import Decimal
from typing import Any, cast

import pytest
from pydantic import ValidationError

from domain import (
    BusinessRuleError,
    InvalidOrderStateError,
    Order,
    OrderLineNotFoundError,
    OrderStatus,
    Product,
)

ProductFactory = Callable[..., Product]


@pytest.fixture
def draft(make_product: ProductFactory) -> Order:
    order = Order("order-1")
    order.add_line(make_product())
    return order


def test_new_order_is_empty_draft() -> None:
    order = Order(" order-1 ")

    assert order.order_id == "order-1"
    assert order.status is OrderStatus.DRAFT
    assert order.lines == ()
    assert order.currency is None
    assert order.total == Decimal("0")


def test_order_id_must_not_be_empty() -> None:
    with pytest.raises(BusinessRuleError, match="order id"):
        Order(" ")


def test_order_id_cannot_be_changed() -> None:
    with pytest.raises(AttributeError):
        cast(Any, Order("order-1")).order_id = "order-2"


def test_add_line_merges_same_product_and_calculates_total(
    make_product: ProductFactory,
) -> None:
    order = Order("order-1")

    order.add_line(make_product(price="10.25"), 2)
    order.add_line(make_product("gadget"))
    order.add_line(make_product(price="10.25"), 1)

    assert [(line.product_id, line.quantity) for line in order.lines] == [
        ("widget", 3),
        ("gadget", 1),
    ]
    assert order.currency == "USD"
    assert order.total == Decimal("33.25")


def test_order_rejects_mixed_currencies(
    draft: Order, make_product: ProductFactory
) -> None:
    with pytest.raises(BusinessRuleError, match="same currency"):
        draft.add_line(make_product("euro", currency="EUR"))


def test_order_rejects_conflicting_product_snapshot(
    draft: Order, make_product: ProductFactory
) -> None:
    with pytest.raises(BusinessRuleError, match="conflicting"):
        draft.add_line(make_product(name="Renamed"))


@pytest.mark.parametrize("quantity", [0, -1])
def test_order_rejects_non_positive_quantity(
    draft: Order, make_product: ProductFactory, quantity: int
) -> None:
    with pytest.raises(ValidationError):
        draft.add_line(make_product(), quantity)


def test_remove_line(draft: Order) -> None:
    draft.remove_line("widget")

    assert draft.lines == ()


def test_remove_missing_line_is_rejected(draft: Order) -> None:
    with pytest.raises(OrderLineNotFoundError, match="no line for product 'missing'"):
        draft.remove_line("missing")


def test_order_can_be_submitted_and_approved(draft: Order) -> None:
    statuses = []
    for transition in (Order.submit, Order.approve):
        transition(draft)
        statuses.append(draft.status)

    assert statuses == [OrderStatus.SUBMITTED, OrderStatus.APPROVED]


@pytest.mark.parametrize("prepare", [lambda order: None, Order.submit])
def test_draft_and_submitted_orders_can_be_cancelled(
    draft: Order, prepare: Callable[[Order], object]
) -> None:
    prepare(draft)

    draft.cancel()

    assert draft.status is OrderStatus.CANCELLED


def test_empty_order_cannot_be_submitted() -> None:
    with pytest.raises(InvalidOrderStateError, match="empty"):
        Order("order-1").submit()


@pytest.mark.parametrize(
    ("steps", "transition"),
    [
        ([], Order.approve),
        ([Order.submit], Order.submit),
        ([Order.submit, Order.approve], Order.cancel),
        ([Order.cancel], Order.cancel),
    ],
)
def test_transition_not_allowed_in_current_state(
    draft: Order,
    steps: list[Callable[[Order], object]],
    transition: Callable[[Order], object],
) -> None:
    for step in steps:
        step(draft)

    with pytest.raises(InvalidOrderStateError):
        transition(draft)


def test_submitted_order_cannot_be_edited(
    draft: Order, make_product: ProductFactory
) -> None:
    draft.submit()

    with pytest.raises(InvalidOrderStateError):
        draft.add_line(make_product())
    with pytest.raises(InvalidOrderStateError):
        draft.remove_line("widget")


def test_order_identity_is_based_on_order_id(draft: Order) -> None:
    assert draft == Order("order-1")
    assert hash(draft) == hash(Order("order-1"))


def test_restore_rebuilds_saved_state(draft: Order) -> None:
    order = Order.restore("order-1", OrderStatus.SUBMITTED, draft.lines)

    assert order.status is OrderStatus.SUBMITTED
    assert order.lines == draft.lines


def test_restore_enforces_order_rules(
    draft: Order, make_product: ProductFactory
) -> None:
    euro_order = Order("euro")
    euro_order.add_line(make_product("euro", currency="EUR"))

    with pytest.raises(BusinessRuleError, match="same currency"):
        Order.restore("order-1", OrderStatus.DRAFT, [*draft.lines, *euro_order.lines])
