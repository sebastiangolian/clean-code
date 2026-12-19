from decimal import Decimal

import pytest

from clean_code.application import AlreadyExistsError, NotFoundError, ProductService
from clean_code.domain import Manufacturer, Product
from clean_code.infrastructure import InMemoryProductRepository


@pytest.fixture
def service() -> ProductService:
    return ProductService(InMemoryProductRepository())


@pytest.fixture
def product() -> Product:
    return Product(
        product_id="widget",
        name="Widget",
        manufacturer=Manufacturer(manufacturer_id="acme", name="Acme Ltd."),
        unit_price=Decimal("2.50"),
        currency="USD",
    )


def test_create_stores_product_for_later_lookup(
    service: ProductService, product: Product
) -> None:
    assert service.create(product) == product
    assert service.get("widget") == product


def test_create_rejects_duplicate_product_id(
    service: ProductService, product: Product
) -> None:
    service.create(product)

    with pytest.raises(AlreadyExistsError, match="widget"):
        service.create(product)


def test_get_rejects_unknown_product(service: ProductService) -> None:
    with pytest.raises(NotFoundError, match="missing"):
        service.get("missing")
