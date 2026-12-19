from decimal import Decimal

import pytest
from pydantic import ValidationError

from clean_code.domain import Manufacturer, Order, OrderStatus, Product
from clean_code.validation.models import (
    OrderInput,
    OrderLineInput,
    ProductInput,
)


def test_product_input_validates_nested_manufacturer_and_normalizes_currency() -> None:
    data = ProductInput.model_validate(
        {
            "product_id": "widget",
            "name": "Widget",
            "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
            "unit_price": "12.50",
            "currency": " usd ",
        }
    )

    assert isinstance(data.manufacturer, Manufacturer)
    assert data.manufacturer.manufacturer_id == "acme"
    assert data.unit_price == Decimal("12.50")
    assert data.currency == "USD"


@pytest.mark.parametrize("price", ["-0.01", "-1", "NaN", "Infinity", "-Infinity"])
def test_product_input_rejects_negative_or_non_finite_price(price: str) -> None:
    with pytest.raises(ValidationError):
        ProductInput.model_validate(
            {
                "product_id": "widget",
                "name": "Widget",
                "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
                "unit_price": price,
                "currency": "USD",
            }
        )


@pytest.mark.parametrize("price", [1.25, True])
def test_product_input_rejects_binary_float_and_boolean_price(price: object) -> None:
    with pytest.raises(ValidationError):
        ProductInput.model_validate(
            {
                "product_id": "widget",
                "name": "Widget",
                "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
                "unit_price": price,
                "currency": "USD",
            }
        )


@pytest.mark.parametrize("currency", ["US", "USDD", "1SD", "PL€", ""])
def test_product_input_rejects_invalid_currency(currency: str) -> None:
    with pytest.raises(ValidationError):
        ProductInput.model_validate(
            {
                "product_id": "widget",
                "name": "Widget",
                "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
                "unit_price": "1.00",
                "currency": currency,
            }
        )


def test_order_line_input_accepts_positive_strict_integer_quantity() -> None:
    line = OrderLineInput.model_validate(
        {
            "product_id": "widget",
            "product_name": "Widget",
            "manufacturer_id": "acme",
            "manufacturer_name": "Acme",
            "quantity": 2,
            "unit_price": "0",
            "currency": "eur",
        }
    )

    assert line.quantity == 2
    assert line.unit_price == Decimal("0")
    assert line.currency == "EUR"


@pytest.mark.parametrize("quantity", [0, -1])
def test_order_line_input_rejects_non_positive_quantity(quantity: int) -> None:
    with pytest.raises(ValidationError):
        OrderLineInput.model_validate(
            {
                "product_id": "widget",
                "product_name": "Widget",
                "manufacturer_id": "acme",
                "manufacturer_name": "Acme",
                "quantity": quantity,
                "unit_price": "1.00",
                "currency": "USD",
            }
        )


@pytest.mark.parametrize("quantity", [True, 1.5, "2"])
def test_order_line_input_rejects_non_integer_quantity(quantity: object) -> None:
    with pytest.raises(ValidationError):
        OrderLineInput.model_validate(
            {
                "product_id": "widget",
                "product_name": "Widget",
                "manufacturer_id": "acme",
                "manufacturer_name": "Acme",
                "quantity": quantity,
                "unit_price": "1.00",
                "currency": "USD",
            }
        )


def test_order_input_defaults_to_empty_draft_lines() -> None:
    order = OrderInput(order_id="order-1")

    assert order.lines == []


def test_order_input_validates_every_nested_line() -> None:
    with pytest.raises(ValidationError):
        OrderInput.model_validate(
            {
                "order_id": "order-1",
                "lines": [
                    {
                        "product_id": "widget",
                        "product_name": "Widget",
                        "manufacturer_id": "acme",
                        "manufacturer_name": "Acme",
                        "quantity": 0,
                        "unit_price": "1.00",
                        "currency": "USD",
                    }
                ],
            }
        )


def test_input_models_reject_unknown_fields() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        ProductInput.model_validate(
            {
                "product_id": "widget",
                "name": "Widget",
                "manufacturer": {"manufacturer_id": "acme", "name": "Acme"},
                "unit_price": "1.00",
                "currency": "USD",
                "unexpected": True,
            }
        )


def test_order_input_strips_identifier_and_defaults_lines() -> None:
    order = OrderInput.model_validate({"order_id": " order-1 "})

    assert order.order_id == "order-1"
    assert order.lines == []


def test_order_input_rejects_blank_identifier() -> None:
    with pytest.raises(ValidationError):
        OrderInput.model_validate({"order_id": "  "})


def test_input_assignment_validation_preserves_previous_value() -> None:
    data = OrderLineInput(
        product_id="widget",
        product_name="Widget",
        manufacturer_id="acme",
        manufacturer_name="Acme",
        quantity=2,
        unit_price=Decimal("1.00"),
        currency="USD",
    )

    with pytest.raises(ValidationError):
        data.quantity = 0

    assert data.quantity == 2


@pytest.fixture
def manufacturer() -> Manufacturer:
    return Manufacturer(manufacturer_id="acme", name="Acme Ltd.")


@pytest.fixture
def product(manufacturer: Manufacturer) -> Product:
    return Product(
        product_id="widget",
        name="Widget",
        manufacturer=manufacturer,
        unit_price=Decimal("2.50"),
        currency="USD",
    )


def test_product_mapping_is_bidirectional(product: Product) -> None:
    request = ProductInput.from_domain(product)

    assert request == ProductInput(
        product_id="widget",
        name="Widget",
        manufacturer=product.manufacturer,
        unit_price=Decimal("2.50"),
        currency="USD",
    )
    restored = request.to_domain()
    assert restored == product
    assert restored.manufacturer == product.manufacturer


def test_order_line_mapping_is_bidirectional(product: Product) -> None:
    order = Order(order_id="order-1")
    order.add_product(product, quantity=3)
    line = order.lines[0]

    request = OrderLineInput.from_domain(line)

    assert request == OrderLineInput(
        product_id="widget",
        product_name="Widget",
        manufacturer_id="acme",
        manufacturer_name="Acme Ltd.",
        quantity=3,
        unit_price=Decimal("2.50"),
        currency="USD",
    )
    assert request.to_domain() == line


def test_order_mapping_preserves_lines_and_total(product: Product) -> None:
    order = Order(order_id="order-1")
    order.add_product(product, quantity=3)

    request = OrderInput.from_domain(order)
    restored = request.to_domain()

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
    restored = OrderInput.from_domain(Order(order_id="empty")).to_domain()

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
        request.to_domain()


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
        request.to_domain()


def test_order_from_domain_does_not_restore_lifecycle_status(product: Product) -> None:
    order = Order(order_id="submitted")
    order.add_product(product)
    order.submit()

    restored = OrderInput.from_domain(order).to_domain()

    assert restored.status is OrderStatus.DRAFT
