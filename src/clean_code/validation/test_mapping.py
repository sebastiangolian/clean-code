"""Tests for explicit conversions between request and domain models."""

from decimal import Decimal

import pytest

from clean_code.domain import Manufacturer, Order, OrderStatus, Product
from clean_code.validation.mapping import (
    manufacturer_from_domain,
    manufacturer_to_domain,
    order_from_domain,
    order_line_from_domain,
    order_line_to_domain,
    order_to_domain,
    product_from_domain,
    product_to_domain,
)
from clean_code.validation.models import (
    ManufacturerInput,
    OrderInput,
    OrderLineInput,
    ProductInput,
)


@pytest.fixture
def manufacturer() -> Manufacturer:
    return Manufacturer("acme", "Acme Ltd.")


@pytest.fixture
def product(manufacturer: Manufacturer) -> Product:
    return Product("widget", "Widget", manufacturer, Decimal("2.50"), "USD")


def test_manufacturer_mapping_is_bidirectional(manufacturer: Manufacturer) -> None:
    request = manufacturer_from_domain(manufacturer)

    assert request == ManufacturerInput(manufacturer_id="acme", name="Acme Ltd.")
    assert manufacturer_to_domain(request) == manufacturer


def test_product_mapping_is_bidirectional(product: Product) -> None:
    request = product_from_domain(product)

    assert request == ProductInput(
        product_id="widget",
        name="Widget",
        manufacturer=ManufacturerInput(
            manufacturer_id="acme",
            name="Acme Ltd.",
        ),
        unit_price=Decimal("2.50"),
        currency="USD",
    )
    restored = product_to_domain(request)
    assert restored == product
    assert restored.manufacturer == product.manufacturer


def test_order_line_mapping_is_bidirectional(product: Product) -> None:
    order = Order("order-1")
    order.add_product(product, quantity=3)
    line = order.lines[0]

    request = order_line_from_domain(line)

    assert request == OrderLineInput(
        product_id="widget",
        product_name="Widget",
        manufacturer_id="acme",
        manufacturer_name="Acme Ltd.",
        quantity=3,
        unit_price=Decimal("2.50"),
        currency="USD",
    )
    assert order_line_to_domain(request) == line


def test_order_mapping_preserves_lines_and_total(product: Product) -> None:
    order = Order("order-1")
    order.add_product(product, quantity=3)

    request = order_from_domain(order)
    restored = order_to_domain(request)

    assert request == OrderInput(
        order_id="order-1",
        lines=[
            OrderLineInput(
                product_id="widget",
                product_name="Widget",
                manufacturer_id="acme",
                manufacturer_name="Acme Ltd.",
                quantity=3,
                unit_price=Decimal("2.50"),
                currency="USD",
            )
        ],
    )
    assert restored.order_id == order.order_id
    assert restored.lines == order.lines
    assert restored.total == order.total
    assert restored.status is OrderStatus.DRAFT


def test_order_mapping_preserves_empty_order() -> None:
    restored = order_to_domain(order_from_domain(Order("empty")))

    assert restored.order_id == "empty"
    assert restored.lines == ()
    assert restored.total == Decimal("0")


def test_order_mapping_delegates_mixed_currency_rule_to_domain() -> None:
    request = OrderInput(
        order_id="order-1",
        lines=[
            OrderLineInput(
                product_id="widget",
                product_name="Widget",
                manufacturer_id="acme",
                manufacturer_name="Acme",
                quantity=1,
                unit_price=Decimal("1.00"),
                currency="USD",
            ),
            OrderLineInput(
                product_id="gadget",
                product_name="Gadget",
                manufacturer_id="acme",
                manufacturer_name="Acme",
                quantity=1,
                unit_price=Decimal("1.00"),
                currency="EUR",
            ),
        ],
    )

    with pytest.raises(ValueError, match="same currency"):
        order_to_domain(request)


def test_order_mapping_delegates_conflicting_snapshot_rule_to_domain() -> None:
    request = OrderInput(
        order_id="order-1",
        lines=[
            OrderLineInput(
                product_id="widget",
                product_name="Widget",
                manufacturer_id="acme",
                manufacturer_name="Acme",
                quantity=1,
                unit_price=Decimal("1.00"),
                currency="USD",
            ),
            OrderLineInput(
                product_id="widget",
                product_name="Renamed widget",
                manufacturer_id="acme",
                manufacturer_name="Acme",
                quantity=1,
                unit_price=Decimal("1.00"),
                currency="USD",
            ),
        ],
    )

    with pytest.raises(ValueError, match="conflicting"):
        order_to_domain(request)


def test_order_from_domain_does_not_restore_lifecycle_status(product: Product) -> None:
    order = Order("submitted")
    order.add_product(product)
    order.submit()

    restored = order_to_domain(order_from_domain(order))

    assert restored.status is OrderStatus.DRAFT
