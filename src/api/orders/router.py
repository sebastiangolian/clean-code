from fastapi import APIRouter, status

from api.orders.schemas import CreateOrderRequest, OrderLineRequest, OrderResponse
from application import OrderService


def create_order_router(service: OrderService) -> APIRouter:
    router = APIRouter(prefix="/orders", tags=["orders"])

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_order(request: CreateOrderRequest) -> OrderResponse:
        lines = [line.to_requested_line() for line in request.lines]
        return OrderResponse.from_domain(service.create(request.order_id, lines))

    @router.get("/{order_id}")
    def get_order(order_id: str) -> OrderResponse:
        return OrderResponse.from_domain(service.get(order_id))

    @router.post("/{order_id}/lines")
    def add_order_line(order_id: str, request: OrderLineRequest) -> OrderResponse:
        order = service.add_product(order_id, request.product_id, request.quantity)
        return OrderResponse.from_domain(order)

    @router.delete("/{order_id}/lines/{product_id}")
    def remove_order_line(order_id: str, product_id: str) -> OrderResponse:
        return OrderResponse.from_domain(service.remove_product(order_id, product_id))

    @router.post("/{order_id}/submit")
    def submit_order(order_id: str) -> OrderResponse:
        return OrderResponse.from_domain(service.submit(order_id))

    @router.post("/{order_id}/approve")
    def approve_order(order_id: str) -> OrderResponse:
        return OrderResponse.from_domain(service.approve(order_id))

    @router.post("/{order_id}/cancel")
    def cancel_order(order_id: str) -> OrderResponse:
        return OrderResponse.from_domain(service.cancel(order_id))

    return router
