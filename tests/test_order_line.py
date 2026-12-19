"""Tests for immutable order-line snapshots."""

from decimal import Decimal

import pytest

from clean_code.domain import Manufacturer, OrderLine, Product


@pytest.fixture
def product() -> Product:
    manufacturer = Manufacturer("acme", "Acme Ltd.")
    return Product("widget", "Widget", manufacturer, Decimal("2.50"), "USD")


def test_order_line_captures_product_snapshot(product: Product) -> None:
    line = OrderLine.from_product(product, quantity=3)

    assert line.product_id == "widget"
    assert line.product_name == "Widget"
    assert line.manufacturer_id == "acme"
    assert line.manufacturer_name == "Acme Ltd."
    assert line.quantity == 3
    assert line.unit_price == Decimal("2.50")
    assert line.currency == "USD"
    assert line.total == Decimal("7.50")


@pytest.mark.parametrize("quantity", [0, -1])
def test_order_line_rejects_non_positive_quantity(
    product: Product, quantity: int
) -> None:
    with pytest.raises(ValueError, match="quantity"):
        OrderLine.from_product(product, quantity)


@pytest.mark.parametrize("quantity", [True, 1.5, "2"])
def test_order_line_rejects_non_integer_quantity(
    product: Product, quantity: object
) -> None:
    with pytest.raises(TypeError, match="quantity"):
        OrderLine.from_product(product, quantity)  # type: ignore[arg-type]


def test_order_line_requires_product_instance() -> None:
    with pytest.raises(TypeError, match="product"):
        OrderLine.from_product("widget")  # type: ignore[arg-type]


def test_added_quantity_returns_new_line_without_mutating_original(
    product: Product,
) -> None:
    original = OrderLine.from_product(product, 2)

    updated = original.with_added_quantity(4)

    assert original.quantity == 2
    assert updated.quantity == 6
    assert updated.total == Decimal("15.00")


@pytest.mark.parametrize("quantity", [0, -2])
def test_adding_invalid_quantity_is_rejected(
    product: Product, quantity: int
) -> None:
    line = OrderLine.from_product(product)

    with pytest.raises(ValueError, match="quantity"):
        line.with_added_quantity(quantity)


@pytest.mark.parametrize("quantity", [True, 1.5])
def test_adding_non_integer_quantity_is_rejected(
    product: Product, quantity: object
) -> None:
    line = OrderLine.from_product(product)

    with pytest.raises(TypeError, match="quantity"):
        line.with_added_quantity(quantity)  # type: ignore[arg-type]


def test_snapshot_comparison_ignores_quantity(product: Product) -> None:
    first = OrderLine.from_product(product, 1)
    second = OrderLine.from_product(product, 5)

    assert first.has_same_product_snapshot(second)
