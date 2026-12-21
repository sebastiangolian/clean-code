from collections.abc import Callable
from decimal import Decimal
from typing import Any, cast

import pytest

from domain.ordering import (
    HasMinimumSubtotal,
    InvalidOrderStateError,
    Order,
    OrderCancelled,
    OrderItemNotFoundError,
    OrderStatus,
    OrderSubmitted,
    PercentageDiscount,
    PriceBreakdown,
    PricingService,
    ProductSnapshot,
)
from domain.shared import Address, BusinessRuleError, Money

SnapshotFactory = Callable[..., ProductSnapshot]
NO_DISCOUNTS = PricingService()
USD_0 = Money(amount=Decimal("0"), currency="USD")
ADDRESS = Address(
    street="Main Street 1", city="Springfield", postal_code="12345", country="US"
)


class AlwaysPriced:
    def price(self, order: Order) -> PriceBreakdown:
        return PriceBreakdown(subtotal=USD_0, discount=USD_0)


def submit(order: Order) -> None:
    order.submit(NO_DISCOUNTS, ADDRESS)


@pytest.fixture
def draft(make_snapshot: SnapshotFactory) -> Order:
    order = Order("order-1", "customer-1")
    order.add_item(make_snapshot())
    return order


def test_new_order_is_empty_draft() -> None:
    order = Order("order-1", "customer-1")

    assert order.id == "order-1"
    assert order.status is OrderStatus.DRAFT
    assert order.items == ()
    assert order.currency is None
    assert order.subtotal is None


@pytest.mark.parametrize("order_id", ["", " ", " order-1 "])
def test_order_id_must_be_non_empty_without_padding(order_id: str) -> None:
    with pytest.raises(BusinessRuleError, match="order id"):
        Order(order_id, "customer-1")


def test_order_id_cannot_be_changed() -> None:
    with pytest.raises(AttributeError):
        cast(Any, Order("order-1", "customer-1")).id = "order-2"


def test_add_item_merges_same_product_and_calculates_subtotal(
    make_snapshot: SnapshotFactory,
) -> None:
    order = Order("order-1", "customer-1")

    order.add_item(make_snapshot(price="10.25"), 2)
    order.add_item(make_snapshot("gadget"))
    order.add_item(make_snapshot(price="10.25"), 1)

    assert [(item.product.id, item.quantity) for item in order.items] == [
        ("widget", 3),
        ("gadget", 1),
    ]
    assert order.currency == "USD"
    assert order.subtotal == Money(amount=Decimal("33.25"), currency="USD")


def test_order_rejects_mixed_currencies(
    draft: Order, make_snapshot: SnapshotFactory
) -> None:
    with pytest.raises(BusinessRuleError, match="same currency"):
        draft.add_item(make_snapshot("euro", currency="EUR"))


def test_order_rejects_conflicting_product_snapshot(
    draft: Order, make_snapshot: SnapshotFactory
) -> None:
    with pytest.raises(BusinessRuleError, match="conflicting"):
        draft.add_item(make_snapshot(name="Renamed"))


@pytest.mark.parametrize("quantity", [0, -1, True])
def test_order_rejects_non_positive_quantity(
    draft: Order, make_snapshot: SnapshotFactory, quantity: int
) -> None:
    with pytest.raises(BusinessRuleError, match="quantity"):
        draft.add_item(make_snapshot(), quantity)


def test_remove_item_drops_it_from_order(draft: Order) -> None:
    draft.remove_item("widget")

    assert draft.items == ()


def test_remove_missing_item_is_rejected(draft: Order) -> None:
    with pytest.raises(OrderItemNotFoundError, match="no item for product 'missing'"):
        draft.remove_item("missing")


def test_order_can_be_submitted_and_approved(draft: Order) -> None:
    statuses = []
    for transition in (submit, Order.approve):
        transition(draft)
        statuses.append(draft.status)

    assert statuses == [OrderStatus.SUBMITTED, OrderStatus.APPROVED]


@pytest.mark.parametrize("prepare", [lambda order: None, submit])
def test_draft_and_submitted_orders_can_be_cancelled(
    draft: Order, prepare: Callable[[Order], object]
) -> None:
    prepare(draft)

    draft.cancel()

    assert draft.status is OrderStatus.CANCELLED


def test_empty_order_cannot_be_submitted_whatever_the_pricing() -> None:
    with pytest.raises(InvalidOrderStateError, match="empty"):
        Order("order-1", "customer-1").submit(AlwaysPriced(), ADDRESS)


@pytest.mark.parametrize(
    ("steps", "transition"),
    [
        ([], Order.approve),
        ([submit], submit),
        ([submit, Order.approve], Order.cancel),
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
    draft: Order, make_snapshot: SnapshotFactory
) -> None:
    draft.submit(NO_DISCOUNTS, ADDRESS)

    with pytest.raises(InvalidOrderStateError):
        draft.add_item(make_snapshot())
    with pytest.raises(InvalidOrderStateError):
        draft.remove_item("widget")


def test_order_identity_is_based_on_order_id(draft: Order) -> None:
    assert draft == Order("order-1", "customer-1")
    assert hash(draft) == hash(Order("order-1", "customer-1"))


def test_restore_rebuilds_saved_state(draft: Order) -> None:
    draft.submit(NO_DISCOUNTS, ADDRESS)

    order = Order.restore(
        "order-1",
        "customer-1",
        draft.status,
        draft.items,
        draft.agreed_price,
        draft.shipping_address,
    )

    assert order.status is OrderStatus.SUBMITTED
    assert order.items == draft.items
    assert order.agreed_price == draft.agreed_price


def test_restore_rejects_product_listed_twice(draft: Order) -> None:
    with pytest.raises(BusinessRuleError, match="more than once"):
        Order.restore(
            "order-1", "customer-1", OrderStatus.DRAFT, [*draft.items, *draft.items]
        )


@pytest.mark.parametrize(
    ("status", "with_items", "with_agreed_price", "message"),
    [
        (OrderStatus.SUBMITTED, True, False, "must have an agreed price"),
        (OrderStatus.APPROVED, False, False, "must have an agreed price"),
        (OrderStatus.DRAFT, True, True, "does not match"),
        (OrderStatus.SUBMITTED, False, True, "does not match"),
    ],
)
def test_restore_rejects_price_inconsistent_with_status(
    draft: Order,
    status: OrderStatus,
    with_items: bool,
    with_agreed_price: bool,
    message: str,
) -> None:
    items = draft.items if with_items else ()
    agreed_price = NO_DISCOUNTS.price(draft) if with_agreed_price else None
    address = ADDRESS if with_agreed_price else None

    with pytest.raises(BusinessRuleError, match=message):
        Order.restore("order-1", "customer-1", status, items, agreed_price, address)


def test_order_with_part_of_the_stock_missing_stays_submitted(
    draft: Order, make_snapshot: SnapshotFactory
) -> None:
    draft.add_item(make_snapshot("gadget"), 2)
    submit(draft)
    draft.pull_events()

    draft.record_missing_stock({"widget": 1, "gadget": 1})

    assert draft.status is OrderStatus.SUBMITTED
    assert [item.missing_quantity for item in draft.items] == [1, 1]
    assert draft.pull_events() == ()


def test_order_with_all_stock_missing_is_cancelled(draft: Order) -> None:
    submit(draft)
    draft.pull_events()

    draft.record_missing_stock({"widget": 1})

    assert draft.status is OrderStatus.CANCELLED
    assert draft.pull_events() == (OrderCancelled(order_id="order-1"),)


def test_missing_stock_can_be_recorded_only_for_submitted_order(draft: Order) -> None:
    with pytest.raises(InvalidOrderStateError, match="only for a submitted order"):
        draft.record_missing_stock({"widget": 1})


def test_missing_stock_of_unknown_product_changes_nothing(draft: Order) -> None:
    submit(draft)

    with pytest.raises(OrderItemNotFoundError, match="no item for product 'gadget'"):
        draft.record_missing_stock({"widget": 1, "gadget": 1})

    assert draft.items[0].missing_quantity == 0


def test_restore_rejects_draft_with_missing_stock(draft: Order) -> None:
    items = [item.with_missing_quantity(1) for item in draft.items]

    with pytest.raises(BusinessRuleError, match="draft order cannot have missing"):
        Order.restore("order-1", "customer-1", OrderStatus.DRAFT, items)


def test_cancelled_empty_draft_can_be_restored() -> None:
    order = Order.restore("order-1", "customer-1", OrderStatus.CANCELLED, ())

    assert order.status is OrderStatus.CANCELLED
    assert order.agreed_price is None


def test_restore_enforces_order_rules(
    draft: Order, make_snapshot: SnapshotFactory
) -> None:
    euro_order = Order("euro", "customer-1")
    euro_order.add_item(make_snapshot("euro", currency="EUR"))

    with pytest.raises(BusinessRuleError, match="same currency"):
        Order.restore(
            "order-1",
            "customer-1",
            OrderStatus.DRAFT,
            [*draft.items, *euro_order.items],
        )


def test_transition_error_names_both_statuses(draft: Order) -> None:
    with pytest.raises(InvalidOrderStateError, match="from 'draft' to 'approved'"):
        draft.approve()


def test_lifecycle_changes_record_events(draft: Order) -> None:
    draft.submit(NO_DISCOUNTS, ADDRESS)
    draft.cancel()

    assert draft.pull_events() == (
        OrderSubmitted(
            order_id="order-1", total=Money(amount=Decimal("2.50"), currency="USD")
        ),
        OrderCancelled(order_id="order-1"),
    )
    assert draft.pull_events() == ()


def test_restored_order_has_no_events(draft: Order) -> None:
    order = Order.restore("order-1", "customer-1", OrderStatus.DRAFT, draft.items)

    assert order.pull_events() == ()


def test_submitted_order_keeps_agreed_price_and_event_carries_its_total(
    draft: Order,
) -> None:
    pricing = PricingService(
        [
            PercentageDiscount(
                percent=Decimal("20"), applies_to=HasMinimumSubtotal(USD_0)
            )
        ]
    )

    draft.submit(pricing, ADDRESS)

    assert draft.agreed_price == PriceBreakdown(
        subtotal=Money(amount=Decimal("2.50"), currency="USD"),
        discount=Money(amount=Decimal("0.50"), currency="USD"),
    )
    assert draft.pull_events() == (
        OrderSubmitted(
            order_id="order-1", total=Money(amount=Decimal("2.00"), currency="USD")
        ),
    )


def test_order_belongs_to_a_customer() -> None:
    assert Order("order-1", "customer-1").customer_id == "customer-1"

    with pytest.raises(BusinessRuleError, match="customer id"):
        Order("order-1", "")


def test_submit_fixes_the_shipping_address(draft: Order) -> None:
    assert draft.shipping_address is None

    submit(draft)

    assert draft.shipping_address == ADDRESS


@pytest.mark.parametrize("with_agreed_price", [True, False])
def test_restore_rejects_shipping_address_without_agreed_price_or_back(
    draft: Order, with_agreed_price: bool
) -> None:
    agreed_price = NO_DISCOUNTS.price(draft) if with_agreed_price else None
    address = None if with_agreed_price else ADDRESS

    with pytest.raises(BusinessRuleError, match="shipping address and agreed price"):
        Order.restore(
            "order-1",
            "customer-1",
            OrderStatus.CANCELLED,
            draft.items,
            agreed_price,
            address,
        )
