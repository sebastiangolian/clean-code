from collections.abc import Callable

import pytest

from domain.customers import Customer, CustomerBlockedError, CustomerStatus, Email
from domain.shared import Address, BusinessRuleError

CustomerFactory = Callable[..., Customer]
NEW_ADDRESS = Address(
    street="Oak Avenue 7", city="Shelbyville", postal_code="54321", country="US"
)


def test_new_customer_is_active_and_can_order(make_customer: CustomerFactory) -> None:
    customer = make_customer()

    assert customer.status is CustomerStatus.ACTIVE
    customer.ensure_can_order()


@pytest.mark.parametrize(("customer_id", "name"), [("", "Jan"), ("customer-1", " ")])
def test_customer_needs_id_and_name(customer_id: str, name: str) -> None:
    with pytest.raises(BusinessRuleError):
        Customer(customer_id, name, Email("jan@example.com"), NEW_ADDRESS)


def test_customer_changes_email_and_shipping_address(
    make_customer: CustomerFactory,
) -> None:
    customer = make_customer()

    changed = customer.with_email(Email("jan.kowalski@example.com"))
    changed = changed.with_shipping_address(NEW_ADDRESS)

    assert changed.email == Email("jan.kowalski@example.com")
    assert changed.shipping_address == NEW_ADDRESS
    assert changed == customer
    assert customer.email == Email("jan@example.com")


def test_blocked_customer_cannot_order_until_unblocked(
    make_customer: CustomerFactory,
) -> None:
    customer = make_customer().blocked()

    assert customer.status is CustomerStatus.BLOCKED
    with pytest.raises(CustomerBlockedError, match="'customer-1' is blocked"):
        customer.ensure_can_order()

    customer.unblocked().ensure_can_order()
