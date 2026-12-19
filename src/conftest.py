from collections.abc import Callable
from decimal import Decimal

import pytest

from domain import Manufacturer, Money, Product


@pytest.fixture
def make_product() -> Callable[..., Product]:
    def make(
        product_id: str = "widget",
        *,
        name: str | None = None,
        price: str = "2.50",
        currency: str = "USD",
    ) -> Product:
        return Product(
            product_id=product_id,
            name=name or product_id.title(),
            manufacturer=Manufacturer(manufacturer_id="acme", name="Acme Ltd."),
            price=Money(amount=Decimal(price), currency=currency),
        )

    return make
