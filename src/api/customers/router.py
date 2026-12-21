from fastapi import APIRouter, status

from api.customers.schemas import (
    AddressData,
    ChangeEmailRequest,
    CustomerResponse,
    RegisterCustomerRequest,
)
from application import CustomerService
from domain.customers import Email


def create_customer_router(service: CustomerService) -> APIRouter:
    router = APIRouter(prefix="/customers", tags=["customers"])

    @router.post("", status_code=status.HTTP_201_CREATED)
    def register_customer(request: RegisterCustomerRequest) -> CustomerResponse:
        customer = service.register(
            request.name,
            Email(request.email),
            request.shipping_address.to_domain(),
        )
        return CustomerResponse.from_domain(customer)

    @router.get("/{customer_id}")
    def get_customer(customer_id: str) -> CustomerResponse:
        return CustomerResponse.from_domain(service.get(customer_id))

    @router.put("/{customer_id}/email")
    def change_customer_email(
        customer_id: str, request: ChangeEmailRequest
    ) -> CustomerResponse:
        customer = service.change_email(customer_id, Email(request.email))
        return CustomerResponse.from_domain(customer)

    @router.put("/{customer_id}/shipping-address")
    def change_customer_shipping_address(
        customer_id: str, request: AddressData
    ) -> CustomerResponse:
        customer = service.change_shipping_address(customer_id, request.to_domain())
        return CustomerResponse.from_domain(customer)

    @router.post("/{customer_id}/block")
    def block_customer(customer_id: str) -> CustomerResponse:
        return CustomerResponse.from_domain(service.block(customer_id))

    @router.post("/{customer_id}/unblock")
    def unblock_customer(customer_id: str) -> CustomerResponse:
        return CustomerResponse.from_domain(service.unblock(customer_id))

    return router
