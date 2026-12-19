"""Tests for products and their manufacturer relationship."""

from dataclasses import FrozenInstanceError
from decimal import Decimal
from typing import Any, cast

import pytest

from clean_code.domain import Manufacturer, Product


@pytest.fixture
def manufacturer() -> Manufacturer:
    return Manufacturer("acme", "Acme Ltd.")


def test_product_preserves_manufacturer_and_normalizes_fields(
    manufacturer: Manufacturer,
) -> None:
    product = Product(" widget ", " Widget ", manufacturer, Decimal("12.50"), " usd ")

    assert product.product_id == "widget"
    assert product.name == "Widget"
    assert product.manufacturer is manufacturer
    assert product.unit_price == Decimal("12.50")
    assert product.currency == "USD"


@pytest.mark.parametrize("product_id", ["", " ", "\n"])
def test_product_rejects_empty_identifier(
    manufacturer: Manufacturer, product_id: str
) -> None:
    with pytest.raises(ValueError, match="product_id"):
        Product(product_id, "Widget", manufacturer, Decimal("1"), "USD")


@pytest.mark.parametrize("name", ["", " ", "\n"])
def test_product_rejects_empty_name(manufacturer: Manufacturer, name: str) -> None:
    with pytest.raises(ValueError, match="name"):
        Product("widget", name, manufacturer, Decimal("1"), "USD")


@pytest.mark.parametrize(
    "price", [Decimal("-0.01"), Decimal("NaN"), Decimal("Infinity")]
)
def test_product_rejects_invalid_price(
    manufacturer: Manufacturer, price: Decimal
) -> None:
    with pytest.raises(ValueError, match="unit_price"):
        Product("widget", "Widget", manufacturer, price, "USD")


def test_product_rejects_float_price(manufacturer: Manufacturer) -> None:
    with pytest.raises(TypeError, match="unit_price"):
        Product("widget", "Widget", manufacturer, 1.25, "USD")  # type: ignore[arg-type]


@pytest.mark.parametrize("currency", ["US", "USDD", "1SD", "PL€", ""])
def test_product_rejects_invalid_currency(
    manufacturer: Manufacturer, currency: str
) -> None:
    with pytest.raises(ValueError, match="currency"):
        Product("widget", "Widget", manufacturer, Decimal("1"), currency)


def test_product_requires_manufacturer_instance() -> None:
    with pytest.raises(TypeError, match="manufacturer"):
        Product("widget", "Widget", cast(Any, "Acme"), Decimal("1"), "USD")


@pytest.mark.parametrize(
    ("product_id", "name", "price", "currency"),
    [
        (1, "Widget", Decimal("1"), "USD"),
        ("widget", None, Decimal("1"), "USD"),
        ("widget", "Widget", "1.00", "USD"),
        ("widget", "Widget", Decimal("1"), 123),
    ],
)
def test_product_rejects_invalid_field_types(
    manufacturer: Manufacturer,
    product_id: object,
    name: object,
    price: object,
    currency: object,
) -> None:
    with pytest.raises(TypeError):
        Product(
            cast(Any, product_id),
            cast(Any, name),
            manufacturer,
            cast(Any, price),
            cast(Any, currency),
        )


def test_product_identity_is_based_on_product_id(manufacturer: Manufacturer) -> None:
    other_manufacturer = Manufacturer("other", "Other Ltd.")
    first = Product("widget", "Widget", manufacturer, Decimal("2"), "USD")
    changed = Product(
        "widget", "Different name", other_manufacturer, Decimal("9"), "EUR"
    )

    assert first == changed
    assert hash(first) == hash(changed)


def test_product_is_immutable(manufacturer: Manufacturer) -> None:
    product = Product("widget", "Widget", manufacturer, Decimal("1"), "USD")

    with pytest.raises(FrozenInstanceError):
        product.name = "Changed"  # type: ignore[misc]
