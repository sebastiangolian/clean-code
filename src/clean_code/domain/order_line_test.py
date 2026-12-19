from decimal import Decimal
from typing import Any, cast

import pytest
from pydantic import ValidationError

from clean_code.domain import Manufacturer, OrderLine, Product


@pytest.fixture
def product() -> Product:
    manufacturer = Manufacturer(manufacturer_id="acme", name="Acme Ltd.")
    return Product(
        product_id="widget",
        name="Widget",
        manufacturer=manufacturer,
        unit_price=Decimal("2.50"),
        currency="USD",
    )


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
    with pytest.raises(ValidationError):
        OrderLine.from_product(product, quantity)


@pytest.mark.parametrize("quantity", [True, 1.5, "2"])
def test_order_line_rejects_non_integer_quantity(
    product: Product, quantity: object
) -> None:
    with pytest.raises(ValidationError):
        OrderLine.from_product(product, cast(Any, quantity))


def test_order_line_requires_product_instance() -> None:
    with pytest.raises(ValidationError, match="Product"):
        OrderLine.from_product(cast(Any, "widget"))


def test_added_quantity_returns_new_line_without_mutating_original(
    product: Product,
) -> None:
    original = OrderLine.from_product(product, 2)

    updated = original.with_added_quantity(4)

    assert original.quantity == 2
    assert updated.quantity == 6
    assert updated.total == Decimal("15.00")


@pytest.mark.parametrize("quantity", [0, -2])
def test_adding_invalid_quantity_is_rejected(product: Product, quantity: int) -> None:
    line = OrderLine.from_product(product)

    with pytest.raises(ValidationError):
        line.with_added_quantity(quantity)


@pytest.mark.parametrize("quantity", [True, 1.5])
def test_adding_non_integer_quantity_is_rejected(
    product: Product, quantity: object
) -> None:
    line = OrderLine.from_product(product)

    with pytest.raises(ValidationError):
        line.with_added_quantity(cast(Any, quantity))


def test_snapshot_comparison_ignores_quantity(product: Product) -> None:
    first = OrderLine.from_product(product, 1)
    second = OrderLine.from_product(product, 5)

    assert first.has_same_product_snapshot(second)


def test_order_line_is_immutable(product: Product) -> None:
    line = OrderLine.from_product(product)

    with pytest.raises(ValidationError):
        line.quantity = 2


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("product_id", ""),
        ("product_name", "  "),
        ("manufacturer_id", ""),
        ("manufacturer_name", ""),
        ("quantity", True),
        ("quantity", 1.5),
        ("quantity", 0),
        ("unit_price", Decimal("-0.01")),
        ("unit_price", Decimal("NaN")),
        ("unit_price", Decimal("Infinity")),
        ("unit_price", 1),
        ("currency", "usd"),
        ("currency", "US"),
        ("currency", "PL€"),
    ],
)
def test_order_line_rejects_invalid_field_values(
    product: Product, field: str, value: object
) -> None:
    line = OrderLine.from_product(product)
    values = line.model_dump()
    values[field] = value

    with pytest.raises(ValidationError):
        OrderLine.model_validate(values)


def test_order_line_strips_required_text_fields() -> None:
    line = OrderLine(
        product_id=" widget ",
        product_name=" Widget ",
        manufacturer_id=" acme ",
        manufacturer_name=" Acme Ltd. ",
        quantity=1,
        unit_price=Decimal("2.50"),
        currency="USD",
    )

    assert line.product_id == "widget"
    assert line.product_name == "Widget"
    assert line.manufacturer_id == "acme"
    assert line.manufacturer_name == "Acme Ltd."


@pytest.mark.parametrize("currency", ["usd", "US", "USDD", "PL€", ""])
def test_order_line_rejects_noncanonical_currency(
    product: Product, currency: str
) -> None:
    values = OrderLine.from_product(product).model_dump()
    values["currency"] = currency

    with pytest.raises(ValidationError):
        OrderLine.model_validate(values)


def test_order_line_model_dump_round_trip(product: Product) -> None:
    line = OrderLine.from_product(product, quantity=4)

    assert OrderLine.model_validate(line.model_dump()) == line


def test_order_line_quantity_addition_rejects_boolean(product: Product) -> None:
    line = OrderLine.from_product(product)

    with pytest.raises(ValidationError):
        line.with_added_quantity(cast(Any, True))
