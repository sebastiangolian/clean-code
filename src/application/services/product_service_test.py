from collections.abc import Callable

import pytest

from application import AlreadyExistsError, ProductService
from domain.catalog import Product
from domain.shared import NotFoundError
from infrastructure import InMemoryProductRepository


@pytest.fixture
def service() -> ProductService:
    return ProductService(InMemoryProductRepository())


def test_create_stores_product_for_later_lookup(
    service: ProductService, make_product: Callable[..., Product]
) -> None:
    product = make_product()

    assert service.create(product) == product
    assert service.get("widget") == product


def test_create_rejects_duplicate_product_id(
    service: ProductService, make_product: Callable[..., Product]
) -> None:
    service.create(make_product())

    with pytest.raises(AlreadyExistsError, match="widget"):
        service.create(make_product())


def test_get_rejects_unknown_product(service: ProductService) -> None:
    with pytest.raises(NotFoundError, match="missing"):
        service.get("missing")


def test_delete_removes_product(
    service: ProductService, make_product: Callable[..., Product]
) -> None:
    service.create(make_product())

    service.delete("widget")

    with pytest.raises(NotFoundError, match="widget"):
        service.get("widget")


def test_delete_rejects_unknown_product(service: ProductService) -> None:
    with pytest.raises(NotFoundError, match="missing"):
        service.delete("missing")
