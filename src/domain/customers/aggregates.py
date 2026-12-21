from attrs import evolve, field, frozen

from domain.customers.errors import CustomerBlockedError
from domain.customers.value_objects import CustomerStatus, Email
from domain.shared import Address, AggregateRoot
from domain.shared.validation import non_empty_text


@frozen(eq=False)
class Customer(AggregateRoot):
    id: str = field(validator=non_empty_text("customer id"))
    name: str = field(validator=non_empty_text("customer name"))
    email: Email
    shipping_address: Address
    status: CustomerStatus = CustomerStatus.ACTIVE

    def with_email(self, email: Email) -> Customer:
        return evolve(self, email=email)

    def with_shipping_address(self, shipping_address: Address) -> Customer:
        return evolve(self, shipping_address=shipping_address)

    def blocked(self) -> Customer:
        return evolve(self, status=CustomerStatus.BLOCKED)

    def unblocked(self) -> Customer:
        return evolve(self, status=CustomerStatus.ACTIVE)

    def ensure_can_order(self) -> None:
        if self.status is CustomerStatus.BLOCKED:
            raise CustomerBlockedError(
                f"customer '{self.id}' is blocked and cannot place orders"
            )

    def _identity(self) -> object:
        return self.id
