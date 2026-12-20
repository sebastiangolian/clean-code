from application.ports import EventSubscriber
from application.services.inventory_service import InventoryService
from application.services.order_service import OrderService
from domain.inventory import InsufficientStockError, StockRequest
from domain.ordering import Order, OrderCancelled, OrderStatus, OrderSubmitted


class StockReservationSaga:
    def __init__(self, orders: OrderService, inventory: InventoryService) -> None:
        self._orders = orders
        self._inventory = inventory

    def subscribe_to(self, events: EventSubscriber) -> None:
        events.subscribe(OrderSubmitted, self._on_order_submitted)
        events.subscribe(OrderCancelled, self._on_order_cancelled)

    def _on_order_submitted(self, event: OrderSubmitted) -> None:
        order = self._orders.get(event.order_id)
        if order.status is not OrderStatus.SUBMITTED:
            return
        try:
            self._inventory.reserve(order.id, _stock_requests_for(order))
        except InsufficientStockError:
            self._orders.cancel(order.id)

    def _on_order_cancelled(self, event: OrderCancelled) -> None:
        order = self._orders.get(event.order_id)
        self._inventory.release(order.id, (item.product.id for item in order.items))


def _stock_requests_for(order: Order) -> list[StockRequest]:
    return [
        StockRequest(product_id=item.product.id, quantity=item.quantity)
        for item in order.items
    ]
