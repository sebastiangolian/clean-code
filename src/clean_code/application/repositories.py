from typing import Protocol

from clean_code.domain import Order, Product


class ProductRepository(Protocol):
    def get(self, product_id: str) -> Product | None: ...

    def save(self, product: Product) -> None: ...


class OrderRepository(Protocol):
    def get(self, order_id: str) -> Order | None: ...

    def save(self, order: Order) -> None: ...
