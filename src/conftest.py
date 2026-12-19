from collections.abc import Callable
from decimal import Decimal

import pytest

from domain.catalog import Manufacturer, Product
from domain.ordering import ProductSnapshot
from domain.shared import Money
from infrastructure import InMemoryOrderRepository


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
            id=product_id,
            name=name or product_id.title(),
            manufacturer=Manufacturer(id="acme", name="Acme Ltd."),
            price=Money(amount=Decimal(price), currency=currency),
        )

    return make


@pytest.fixture
def make_snapshot() -> Callable[..., ProductSnapshot]:
    def make(
        product_id: str = "widget",
        *,
        name: str | None = None,
        price: str = "2.50",
        currency: str = "USD",
    ) -> ProductSnapshot:
        return ProductSnapshot(
            id=product_id,
            name=name or product_id.title(),
            manufacturer_id="acme",
            manufacturer_name="Acme Ltd.",
            unit_price=Money(amount=Decimal(price), currency=currency),
        )

    return make


class SequentialOrderRepository(InMemoryOrderRepository):
    def __init__(self) -> None:
        super().__init__()
        self._issued = 0

    def next_id(self) -> str:
        self._issued += 1
        return f"order-{self._issued}"


@pytest.fixture
def order_repository() -> InMemoryOrderRepository:
    return SequentialOrderRepository()
