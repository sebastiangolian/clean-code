from api.fields import CountryCode, NonEmptyText, StrictModel
from domain.customers import Customer, CustomerStatus
from domain.shared import Address


class AddressData(StrictModel):
    street: NonEmptyText
    city: NonEmptyText
    postal_code: NonEmptyText
    country: CountryCode

    def to_domain(self) -> Address:
        return Address(
            street=self.street,
            city=self.city,
            postal_code=self.postal_code,
            country=self.country,
        )

    @classmethod
    def from_domain(cls, address: Address) -> AddressData:
        return cls(
            street=address.street,
            city=address.city,
            postal_code=address.postal_code,
            country=address.country,
        )


class RegisterCustomerRequest(StrictModel):
    name: NonEmptyText
    email: NonEmptyText
    shipping_address: AddressData


class ChangeEmailRequest(StrictModel):
    email: NonEmptyText


class CustomerResponse(StrictModel):
    customer_id: str
    name: str
    email: str
    shipping_address: AddressData
    status: CustomerStatus

    @classmethod
    def from_domain(cls, customer: Customer) -> CustomerResponse:
        return cls(
            customer_id=customer.id,
            name=customer.name,
            email=customer.email.value,
            shipping_address=AddressData.from_domain(customer.shipping_address),
            status=customer.status,
        )
