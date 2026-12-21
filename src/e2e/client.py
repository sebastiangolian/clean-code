from fastapi.testclient import TestClient
from pydantic import BaseModel

from api.inventory.schemas import RestockRequest, StockItemResponse
from api.orders.schemas import CreateOrderRequest, OrderItemRequest, OrderResponse
from api.products.schemas import CreateProductRequest, ProductResponse


class ApiClient:
    def __init__(self, http: TestClient) -> None:
        self._http = http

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
