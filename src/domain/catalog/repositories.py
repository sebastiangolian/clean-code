from typing import Protocol

from domain.catalog.aggregates import Product


class ProductRepository(Protocol):
    def get(self, product_id: str) -> Product | None: ...

    def save(self, product: Product) -> None: ...

    def delete(self, product_id: str) -> None: ...
