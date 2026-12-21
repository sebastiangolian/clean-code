from application.errors import AlreadyExistsError
from domain.customers import Customer, CustomerRepository, Email
from domain.shared import Address, NotFoundError


class CustomerService:
    def __init__(self, customers: CustomerRepository) -> None:
        self._customers = customers

    def register(self, name: str, email: Email, shipping_address: Address) -> Customer:
        self._ensure_email_is_free(email)
        customer = Customer(self._customers.next_id(), name, email, shipping_address)
        self._customers.save(customer)
        return customer

    def get(self, customer_id: str) -> Customer:
        customer = self._customers.get(customer_id)
        if customer is None:
            raise NotFoundError(f"customer '{customer_id}' was not found")
        return customer

    def change_email(self, customer_id: str, email: Email) -> Customer:
        customer = self.get(customer_id)
        if email != customer.email:
            self._ensure_email_is_free(email)
        customer = customer.with_email(email)
        self._customers.save(customer)
        return customer

    def change_shipping_address(
        self, customer_id: str, shipping_address: Address
    ) -> Customer:
        customer = self.get(customer_id).with_shipping_address(shipping_address)
        self._customers.save(customer)
        return customer

    def block(self, customer_id: str) -> Customer:
        customer = self.get(customer_id).blocked()
        self._customers.save(customer)
        return customer

    def unblock(self, customer_id: str) -> Customer:
        customer = self.get(customer_id).unblocked()
        self._customers.save(customer)
        return customer

    def _ensure_email_is_free(self, email: Email) -> None:
        if self._customers.find_by_email(email) is not None:
            raise AlreadyExistsError(
                f"a customer with email '{email.value}' already exists"
            )
