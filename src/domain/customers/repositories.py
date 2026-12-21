from typing import Protocol

from domain.customers.aggregates import Customer
from domain.customers.value_objects import Email


class CustomerRepository(Protocol):
    def get(self, customer_id: str) -> Customer | None: ...

    def find_by_email(self, email: Email) -> Customer | None: ...

    def next_id(self) -> str: ...

    def save(self, customer: Customer) -> None: ...
