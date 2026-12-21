import pytest

from application import AlreadyExistsError, CustomerService
from domain.customers import CustomerStatus, Email
from domain.shared import Address, NotFoundError
from infrastructure import InMemoryCustomerRepository

HOME = Address(
    street="Main Street 1", city="Springfield", postal_code="12345", country="US"
)
NEW_ADDRESS = Address(
    street="Oak Avenue 7", city="Shelbyville", postal_code="54321", country="US"
)


@pytest.fixture
def service() -> CustomerService:
    return CustomerService(InMemoryCustomerRepository())


def test_register_saves_active_customer(service: CustomerService) -> None:
    customer = service.register("Jan Kowalski", Email("jan@example.com"), HOME)

    stored = service.get(customer.id)
    assert (stored.name, stored.email, stored.shipping_address, stored.status) == (
        "Jan Kowalski",
        Email("jan@example.com"),
        HOME,
        CustomerStatus.ACTIVE,
    )


def test_register_rejects_email_already_in_use(service: CustomerService) -> None:
    service.register("Jan Kowalski", Email("jan@example.com"), HOME)

    with pytest.raises(AlreadyExistsError, match="'jan@example.com' already exists"):
        service.register("Jan Nowak", Email("JAN@example.com"), HOME)


def test_get_rejects_unknown_customer(service: CustomerService) -> None:
    with pytest.raises(NotFoundError, match="customer 'missing'"):
        service.get("missing")


def test_change_email_is_persisted_and_keeps_emails_unique(
    service: CustomerService,
) -> None:
    jan = service.register("Jan Kowalski", Email("jan@example.com"), HOME)
    service.register("Anna Nowak", Email("anna@example.com"), HOME)

    service.change_email(jan.id, Email("jan@example.com"))
    service.change_email(jan.id, Email("jan.kowalski@example.com"))

    assert service.get(jan.id).email == Email("jan.kowalski@example.com")
    with pytest.raises(AlreadyExistsError):
        service.change_email(jan.id, Email("anna@example.com"))


def test_shipping_address_and_blocking_are_persisted(
    service: CustomerService,
) -> None:
    customer = service.register("Jan Kowalski", Email("jan@example.com"), HOME)

    service.change_shipping_address(customer.id, NEW_ADDRESS)
    service.block(customer.id)

    stored = service.get(customer.id)
    assert (stored.shipping_address, stored.status) == (
        NEW_ADDRESS,
        CustomerStatus.BLOCKED,
    )
    assert service.unblock(customer.id).status is CustomerStatus.ACTIVE
