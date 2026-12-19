from decimal import Decimal
from typing import Any, cast

import pytest
from pydantic import ValidationError

from clean_code.domain import Manufacturer, Product


@pytest.fixture
def manufacturer() -> Manufacturer:
    return Manufacturer(manufacturer_id="acme", name="Acme Ltd.")


def test_product_preserves_manufacturer_and_normalizes_fields(
    manufacturer: Manufacturer,
) -> None:
    product = Product(
        product_id=" widget ",
        name=" Widget ",
        manufacturer=manufacturer,
        unit_price=Decimal("12.50"),
        currency=" usd ",
    )

    assert product.product_id == "widget"
    assert product.name == "Widget"
    assert product.manufacturer is manufacturer
    assert product.unit_price == Decimal("12.50")
    assert product.currency == "USD"


@pytest.mark.parametrize("product_id", ["", " ", "\n"])
def test_product_rejects_empty_identifier(
    manufacturer: Manufacturer, product_id: str
) -> None:
    with pytest.raises(ValidationError, match="product_id"):
        Product(
            product_id=product_id,
            name="Widget",
            manufacturer=manufacturer,
            unit_price=Decimal("1"),
            currency="USD",
        )


@pytest.mark.parametrize("name", ["", " ", "\n"])
def test_product_rejects_empty_name(manufacturer: Manufacturer, name: str) -> None:
    with pytest.raises(ValueError, match="name"):
        Product(
            product_id="widget",
            name=name,
            manufacturer=manufacturer,
            unit_price=Decimal("1"),
            currency="USD",
        )


@pytest.mark.parametrize(
    "price", [Decimal("-0.01"), Decimal("NaN"), Decimal("Infinity")]
)
def test_product_rejects_invalid_price(
    manufacturer: Manufacturer, price: Decimal
) -> None:
    with pytest.raises(ValueError, match="unit_price"):
        Product(
            product_id="widget",
            name="Widget",
            manufacturer=manufacturer,
            unit_price=price,
            currency="USD",
        )


def test_product_rejects_float_price(manufacturer: Manufacturer) -> None:
    with pytest.raises(ValidationError, match="unit_price"):
        Product(
            product_id="widget",
            name="Widget",
            manufacturer=manufacturer,
            unit_price=cast(Any, 1.25),
            currency="USD",
        )


@pytest.mark.parametrize("currency", ["US", "USDD", "1SD", "PL€", ""])
def test_product_rejects_invalid_currency(
    manufacturer: Manufacturer, currency: str
) -> None:
    with pytest.raises(ValueError, match="currency"):
        Product(
            product_id="widget",
            name="Widget",
            manufacturer=manufacturer,
            unit_price=Decimal("1"),
            currency=currency,
        )


def test_product_requires_manufacturer_instance() -> None:
    with pytest.raises(ValidationError, match="manufacturer"):
        Product(
            product_id="widget",
            name="Widget",
            manufacturer=cast(Any, "Acme"),
            unit_price=Decimal("1"),
            currency="USD",
        )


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
    with pytest.raises(ValidationError):
        Product(
            product_id=cast(Any, product_id),
            name=cast(Any, name),
            manufacturer=manufacturer,
            unit_price=cast(Any, price),
            currency=cast(Any, currency),
        )


def test_product_identity_is_based_on_product_id(manufacturer: Manufacturer) -> None:
    other_manufacturer = Manufacturer(manufacturer_id="other", name="Other Ltd.")
    first = Product(
        product_id="widget",
        name="Widget",
        manufacturer=manufacturer,
        unit_price=Decimal("2"),
        currency="USD",
    )
    changed = Product(
        product_id="widget",
        name="Different name",
        manufacturer=other_manufacturer,
        unit_price=Decimal("9"),
        currency="EUR",
    )

    assert first == changed
    assert hash(first) == hash(changed)


def test_product_is_immutable(manufacturer: Manufacturer) -> None:
    product = Product(
        product_id="widget",
        name="Widget",
        manufacturer=manufacturer,
        unit_price=Decimal("1"),
        currency="USD",
    )

    with pytest.raises(ValidationError):
        cast(Any, product).name = "Changed"


@pytest.mark.parametrize(
    "price",
    [Decimal("-1"), Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")],
)
def test_product_rejects_all_non_finite_or_negative_decimal_prices(
    manufacturer: Manufacturer, price: Decimal
) -> None:
    with pytest.raises(ValidationError):
        Product(
            product_id="widget",
            name="Widget",
            manufacturer=manufacturer,
            unit_price=price,
            currency="USD",
        )


@pytest.mark.parametrize("currency", ["US1", "UŚD", "USDD", ""])
def test_product_rejects_currency_outside_three_ascii_letters(
    manufacturer: Manufacturer, currency: str
) -> None:
    with pytest.raises(ValidationError):
        Product(
            product_id="widget",
            name="Widget",
            manufacturer=manufacturer,
            unit_price=Decimal("0"),
            currency=currency,
        )


def test_product_model_dump_round_trip(manufacturer: Manufacturer) -> None:
    product = Product(
        product_id="widget",
        name="Widget",
        manufacturer=manufacturer,
        unit_price=Decimal("0"),
        currency="usd",
    )

    serialized = product.model_dump()

    assert serialized["manufacturer"] == manufacturer.model_dump()

    restored = Product.model_validate({**serialized, "manufacturer": manufacturer})

    assert restored == product
    assert restored.manufacturer == manufacturer
