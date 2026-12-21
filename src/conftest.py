from collections.abc import Callable
from decimal import Decimal

import pytest

from domain.catalog import Manufacturer, Product
from domain.customers import Customer, Email
from domain.ordering import Order, ProductSnapshot
from domain.shared import Address, Money
from infrastructure import InMemoryCustomerRepository, InMemoryOrderRepository

HOME = Address(
    street="Main Street 1", city="Springfield", postal_code="12345", country="US"
)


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
            unit_price=Money(amount=Decimal(price), currency=currency),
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


@pytest.fixture
def usd() -> Callable[[str], Money]:
    def make(amount: str) -> Money:
        return Money(amount=Decimal(amount), currency="USD")

    return make


@pytest.fixture
def make_order() -> Callable[..., Order]:
    def make(product: ProductSnapshot, quantity: int = 1) -> Order:
        order = Order("order-1", "customer-1")
        order.add_item(product, quantity)
        return order

    return make


@pytest.fixture
def make_product_payload() -> Callable[..., dict[str, object]]:
    def make(
        product_id: str = "widget", *, price: str = "2.50", currency: str = "USD"
    ) -> dict[str, object]:
        return {
            "product_id": product_id,
            "name": product_id.title(),
            "manufacturer": {"manufacturer_id": "acme", "name": "Acme Ltd."},
            "unit_price": price,
            "currency": currency,
        }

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


@pytest.fixture
def make_customer() -> Callable[..., Customer]:
    def make(
        customer_id: str = "customer-1", *, email: str = "jan@example.com"
    ) -> Customer:
        return Customer(customer_id, "Jan Kowalski", Email(email), HOME)

    return make


@pytest.fixture
def customer_repository(
    make_customer: Callable[..., Customer],
) -> InMemoryCustomerRepository:
    customers = InMemoryCustomerRepository()
    customers.save(make_customer())
    return customers
