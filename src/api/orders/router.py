from fastapi import APIRouter, status

from api.orders.schemas import CreateOrderRequest, OrderItemRequest, OrderResponse
from application import OrderService
from domain.ordering import Order


def create_order_router(service: OrderService) -> APIRouter:
    router = APIRouter(prefix="/orders", tags=["orders"])

    def respond(order: Order) -> OrderResponse:
        return OrderResponse.from_domain(order, service.price(order))

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_order(request: CreateOrderRequest) -> OrderResponse:
        items = [item.to_requested_item() for item in request.items]
        return respond(service.create(request.customer_id, items))

    @router.get("/{order_id}")
    def get_order(order_id: str) -> OrderResponse:
        return respond(service.get(order_id))

    @router.post("/{order_id}/items")
    def add_order_item(order_id: str, request: OrderItemRequest) -> OrderResponse:
        return respond(service.add_item(order_id, request.product_id, request.quantity))

    @router.delete("/{order_id}/items/{product_id}")
    def remove_order_item(order_id: str, product_id: str) -> OrderResponse:
        return respond(service.remove_item(order_id, product_id))

    @router.post("/{order_id}/submit")
    def submit_order(order_id: str) -> OrderResponse:
        return respond(service.submit(order_id))

    @router.post("/{order_id}/approve")
    def approve_order(order_id: str) -> OrderResponse:
        return respond(service.approve(order_id))

    @router.post("/{order_id}/cancel")
    def cancel_order(order_id: str) -> OrderResponse:
        return respond(service.cancel(order_id))

    return router
