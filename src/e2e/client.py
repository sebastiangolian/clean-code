from fastapi.testclient import TestClient
from pydantic import BaseModel

from api.customers.schemas import (
    AddressData,
    ChangeEmailRequest,
    CustomerResponse,
    RegisterCustomerRequest,
)
from api.inventory.schemas import RestockRequest, StockItemResponse
from api.orders.schemas import CreateOrderRequest, OrderItemRequest, OrderResponse
from api.products.schemas import CreateProductRequest, ProductResponse


class ApiClient:
    def __init__(self, http: TestClient) -> None:
        self._http = http

    def register_customer(self, request: RegisterCustomerRequest) -> CustomerResponse:
        response = self._http.post("/customers", json=_body(request))
        return CustomerResponse.model_validate_json(response.content)

    def get_customer(self, customer_id: str) -> CustomerResponse:
        response = self._http.get(f"/customers/{customer_id}")
        return CustomerResponse.model_validate_json(response.content)

    def change_customer_email(
        self, customer_id: str, request: ChangeEmailRequest
    ) -> CustomerResponse:
        response = self._http.put(
            f"/customers/{customer_id}/email", json=_body(request)
        )
        return CustomerResponse.model_validate_json(response.content)

    def change_customer_shipping_address(
        self, customer_id: str, request: AddressData
    ) -> CustomerResponse:
        response = self._http.put(
            f"/customers/{customer_id}/shipping-address", json=_body(request)
        )
        return CustomerResponse.model_validate_json(response.content)

    def block_customer(self, customer_id: str) -> CustomerResponse:
        response = self._http.post(f"/customers/{customer_id}/block")
        return CustomerResponse.model_validate_json(response.content)

    def unblock_customer(self, customer_id: str) -> CustomerResponse:
        response = self._http.post(f"/customers/{customer_id}/unblock")
        return CustomerResponse.model_validate_json(response.content)

    def create_product(self, request: CreateProductRequest) -> ProductResponse:
        response = self._http.post("/products", json=_body(request))
        return ProductResponse.model_validate_json(response.content)

    def get_product(self, product_id: str) -> ProductResponse:
        response = self._http.get(f"/products/{product_id}")
        return ProductResponse.model_validate_json(response.content)

    def delete_product(self, product_id: str) -> None:
        self._http.delete(f"/products/{product_id}")

    def get_stock_item(self, product_id: str) -> StockItemResponse:
        response = self._http.get(f"/inventory/{product_id}")
        return StockItemResponse.model_validate_json(response.content)

    def restock_product(
        self, product_id: str, request: RestockRequest
    ) -> StockItemResponse:
        response = self._http.post(
            f"/inventory/{product_id}/restock", json=_body(request)
        )
        return StockItemResponse.model_validate_json(response.content)

    def create_order(self, request: CreateOrderRequest) -> OrderResponse:
        response = self._http.post("/orders", json=_body(request))
        return OrderResponse.model_validate_json(response.content)

    def get_order(self, order_id: str) -> OrderResponse:
        response = self._http.get(f"/orders/{order_id}")
        return OrderResponse.model_validate_json(response.content)

    def add_order_item(self, order_id: str, request: OrderItemRequest) -> OrderResponse:
        response = self._http.post(f"/orders/{order_id}/items", json=_body(request))
        return OrderResponse.model_validate_json(response.content)

    def remove_order_item(self, order_id: str, product_id: str) -> OrderResponse:
        response = self._http.delete(f"/orders/{order_id}/items/{product_id}")
        return OrderResponse.model_validate_json(response.content)

    def submit_order(self, order_id: str) -> OrderResponse:
        response = self._http.post(f"/orders/{order_id}/submit")
        return OrderResponse.model_validate_json(response.content)

    def approve_order(self, order_id: str) -> OrderResponse:
        response = self._http.post(f"/orders/{order_id}/approve")
        return OrderResponse.model_validate_json(response.content)

    def cancel_order(self, order_id: str) -> OrderResponse:
        response = self._http.post(f"/orders/{order_id}/cancel")
        return OrderResponse.model_validate_json(response.content)


def _body(request: BaseModel) -> object:
    return request.model_dump(mode="json")
