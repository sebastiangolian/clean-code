from typing import Protocol

from domain.catalog.product import Product


class ProductRepository(Protocol):
    def get(self, product_id: str) -> Product | None: ...

    def save(self, product: Product) -> None: ...
