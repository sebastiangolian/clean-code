from decimal import Decimal
from typing import Any, cast

import pytest
from pydantic import ValidationError

from clean_code.domain import (
    InvalidOrderStateError,
    Manufacturer,
    Order,
    OrderStatus,
    Product,
)


@pytest.fixture
def manufacturer() -> Manufacturer:
    return Manufacturer(manufacturer_id="acme", name="Acme Ltd.")


@pytest.fixture
def product(manufacturer: Manufacturer) -> Product:
    return Product(
        product_id="widget",
        name="Widget",
        manufacturer=manufacturer,
        unit_price=Decimal("10.25"),
        currency="USD",
    )


@pytest.fixture
def second_product(manufacturer: Manufacturer) -> Product:
    return Product(
        product_id="gadget",
        name="Gadget",
        manufacturer=manufacturer,
        unit_price=Decimal("2.50"),
        currency="USD",
    )


def test_new_order_is_empty_draft_with_zero_total() -> None:
    order = Order(order_id=" order-1 ")

    assert order.order_id == "order-1"
    assert order.status is OrderStatus.DRAFT
    assert order.lines == ()
    assert order.currency is None
    assert order.total == Decimal("0")


@pytest.mark.parametrize("order_id", ["", " ", "\n"])
def test_order_rejects_empty_identifier(order_id: str) -> None:
    with pytest.raises(ValidationError, match="order_id"):
        Order(order_id=order_id)


def test_order_rejects_non_string_identifier() -> None:
    with pytest.raises(ValidationError, match="order_id"):
        Order(order_id=cast(Any, 123))


def test_add_product_creates_line_and_calculates_total(
    product: Product,
) -> None:
    order = Order(order_id="order-1")

    order.add_product(product, quantity=3)

    assert len(order.lines) == 1
    assert order.lines[0].product_id == "widget"
    assert order.total == Decimal("30.75")
    assert order.currency == "USD"


def test_adding_same_product_increases_existing_quantity(product: Product) -> None:
    order = Order(order_id="order-1")

    order.add_product(product, 2)
    order.add_product(product, 3)

    assert len(order.lines) == 1
    assert order.lines[0].quantity == 5
    assert order.total == Decimal("51.25")


def test_order_lines_are_exposed_as_immutable_snapshot(
    product: Product,
) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)

    lines = order.lines
    assert isinstance(lines, tuple)
    assert lines == order.lines


def test_order_rejects_mixed_currencies(
    manufacturer: Manufacturer, product: Product
) -> None:
    euro_product = Product(
        product_id="euro",
        name="Euro item",
        manufacturer=manufacturer,
        unit_price=Decimal("1"),
        currency="EUR",
    )
    order = Order(order_id="order-1")
    order.add_product(product)

    with pytest.raises(ValueError, match="same currency"):
        order.add_product(euro_product)

    assert len(order.lines) == 1


@pytest.mark.parametrize("quantity", [0, -1])
def test_order_rejects_non_positive_quantity(product: Product, quantity: int) -> None:
    with pytest.raises(ValidationError, match="quantity"):
        Order(order_id="order-1").add_product(product, quantity)


@pytest.mark.parametrize("quantity", [True, 1.5, "2"])
def test_order_rejects_non_integer_quantity(product: Product, quantity: object) -> None:
    with pytest.raises(ValidationError, match="quantity"):
        Order(order_id="order-1").add_product(product, cast(Any, quantity))


def test_order_rejects_non_product_input() -> None:
    with pytest.raises(ValidationError, match="Product"):
        Order(order_id="order-1").add_product(cast(Any, "widget"))


def test_same_product_id_with_changed_snapshot_is_rejected(
    manufacturer: Manufacturer, product: Product
) -> None:
    changed_product = Product(
        product_id="widget",
        name="New widget",
        manufacturer=manufacturer,
        unit_price=Decimal("11"),
        currency="USD",
    )
    order = Order(order_id="order-1")
    order.add_product(product)

    with pytest.raises(ValueError, match="conflicting"):
        order.add_product(changed_product)

    assert order.lines[0].quantity == 1
    assert order.total == Decimal("10.25")


def test_remove_product_returns_true_and_updates_total(
    product: Product, second_product: Product
) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)
    order.add_product(second_product)

    assert order.remove_product(" widget ") is True
    assert [line.product_id for line in order.lines] == ["gadget"]
    assert order.total == Decimal("2.50")


def test_remove_missing_product_returns_false(product: Product) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)

    assert order.remove_product("missing") is False
    assert len(order.lines) == 1


@pytest.mark.parametrize("product_id", ["", " "])
def test_remove_product_rejects_empty_identifier(product_id: str) -> None:
    with pytest.raises(ValidationError):
        Order(order_id="order-1").remove_product(product_id)


def test_remove_product_rejects_non_string_identifier() -> None:
    with pytest.raises(ValidationError):
        Order(order_id="order-1").remove_product(cast(Any, 123))


def test_cannot_submit_empty_order() -> None:
    order = Order(order_id="order-1")

    with pytest.raises(InvalidOrderStateError, match="empty"):
        order.submit()

    assert order.status is OrderStatus.DRAFT


def _assert_order_status(order: Order, expected: OrderStatus) -> None:
    assert order.status is expected, (
        f"expected order status {expected.value!r}, got {order.status.value!r}"
    )


def test_submit_and_approve_follow_valid_lifecycle(product: Product) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)

    order.submit()
    _assert_order_status(order, OrderStatus.SUBMITTED)

    order.approve()
    _assert_order_status(order, OrderStatus.APPROVED)


def test_draft_order_can_be_cancelled() -> None:
    order = Order(order_id="order-1")

    order.cancel()

    assert order.status is OrderStatus.CANCELLED


def test_submitted_order_can_be_cancelled(product: Product) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)
    order.submit()

    order.cancel()

    assert order.status is OrderStatus.CANCELLED


def test_only_draft_order_can_be_submitted_again(product: Product) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)
    order.submit()

    with pytest.raises(InvalidOrderStateError):
        order.submit()


@pytest.mark.parametrize(
    "initial_status",
    [OrderStatus.DRAFT, OrderStatus.APPROVED, OrderStatus.CANCELLED],
)
def test_only_submitted_order_can_be_approved(
    product: Product, initial_status: OrderStatus
) -> None:
    order = Order(order_id="order-1")
    if initial_status is OrderStatus.APPROVED:
        order.add_product(product)
        order.submit()
        order.approve()
    elif initial_status is OrderStatus.CANCELLED:
        order.cancel()

    with pytest.raises(InvalidOrderStateError):
        order.approve()


@pytest.mark.parametrize(
    "terminal_status", [OrderStatus.APPROVED, OrderStatus.CANCELLED]
)
def test_terminal_order_cannot_be_cancelled_again(
    product: Product, terminal_status: OrderStatus
) -> None:
    order = Order(order_id="order-1")
    if terminal_status is OrderStatus.APPROVED:
        order.add_product(product)
        order.submit()
        order.approve()
    else:
        order.cancel()

    with pytest.raises(InvalidOrderStateError):
        order.cancel()


@pytest.mark.parametrize(
    "operation",
    ["add", "remove"],
)
def test_submitted_order_cannot_be_modified(product: Product, operation: str) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)
    order.submit()

    with pytest.raises(InvalidOrderStateError):
        if operation == "add":
            order.add_product(product)
        else:
            order.remove_product(product.product_id)


@pytest.mark.parametrize(
    "status",
    [OrderStatus.APPROVED, OrderStatus.CANCELLED],
)
def test_terminal_order_cannot_be_modified(
    product: Product, status: OrderStatus
) -> None:
    order = Order(order_id="order-1")
    if status is OrderStatus.APPROVED:
        order.add_product(product)
        order.submit()
        order.approve()
    else:
        order.cancel()

    with pytest.raises(InvalidOrderStateError):
        order.add_product(product)
    with pytest.raises(InvalidOrderStateError):
        order.remove_product("widget")


def test_order_preserves_product_and_manufacturer_snapshot_after_creation(
    manufacturer: Manufacturer,
) -> None:
    product = Product(
        product_id="widget",
        name="Widget",
        manufacturer=manufacturer,
        unit_price=Decimal("3.00"),
        currency="USD",
    )
    order = Order(order_id="order-1")
    order.add_product(product, 2)

    assert order.lines[0].manufacturer_id == manufacturer.manufacturer_id
    assert order.lines[0].manufacturer_name == manufacturer.name
    assert order.total == Decimal("6.00")


def test_order_identifier_cannot_be_changed() -> None:
    order = Order(order_id="order-1")

    with pytest.raises(ValidationError):
        order.order_id = "order-2"


def test_order_state_is_not_exposed_for_direct_mutation(product: Product) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)

    with pytest.raises(AttributeError):
        cast(Any, order).status = OrderStatus.APPROVED


def test_order_lines_collection_cannot_be_mutated_through_property(
    product: Product,
) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)

    exposed_lines = order.lines

    assert isinstance(exposed_lines, tuple)
    assert not hasattr(exposed_lines, "append")
    assert len(order.lines) == 1


def test_order_add_product_is_atomic_when_currency_validation_fails(
    manufacturer: Manufacturer, product: Product
) -> None:
    order = Order(order_id="order-1")
    order.add_product(product, 2)
    euro_product = Product(
        product_id="euro",
        name="Euro",
        manufacturer=manufacturer,
        unit_price=Decimal("1"),
        currency="EUR",
    )

    with pytest.raises(ValueError, match="same currency"):
        order.add_product(euro_product)

    assert len(order.lines) == 1
    assert order.lines[0].quantity == 2
    assert order.total == Decimal("20.50")


def test_order_add_product_is_atomic_when_snapshot_conflicts(
    manufacturer: Manufacturer, product: Product
) -> None:
    order = Order(order_id="order-1")
    order.add_product(product, 2)
    changed = Product(
        product_id="widget",
        name="Changed",
        manufacturer=manufacturer,
        unit_price=Decimal("10.25"),
        currency="USD",
    )

    with pytest.raises(ValueError, match="conflicting"):
        order.add_product(changed, 3)

    assert len(order.lines) == 1
    assert order.lines[0].quantity == 2


def test_order_can_remove_last_line_and_reset_currency_and_total(
    product: Product,
) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)

    assert order.remove_product("widget") is True
    assert order.currency is None
    assert order.total == Decimal("0")
    assert order.lines == ()


def test_order_can_add_another_currency_after_all_lines_are_removed(
    manufacturer: Manufacturer, product: Product
) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)
    order.remove_product(product.product_id)
    euro_product = Product(
        product_id="euro",
        name="Euro",
        manufacturer=manufacturer,
        unit_price=Decimal("1"),
        currency="EUR",
    )

    order.add_product(euro_product)

    assert order.currency == "EUR"
    assert order.total == Decimal("1")


def test_order_identifier_is_validated_when_constructed_from_mapping() -> None:
    with pytest.raises(ValidationError):
        Order.model_validate({"order_id": " ", "unexpected": True})


def test_order_identity_is_based_on_order_id(product: Product) -> None:
    order = Order(order_id="order-1")
    order.add_product(product)
    same_order = Order(order_id="order-1")

    assert order == same_order
    assert hash(order) == hash(same_order)
    assert order != Order(order_id="order-2")
