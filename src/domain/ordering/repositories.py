from typing import Protocol

from domain.ordering.aggregates import Order


class OrderRepository(Protocol):
    def get(self, order_id: str) -> Order | None: ...

    def next_id(self) -> str: ...

    def save(self, order: Order) -> None: ...
