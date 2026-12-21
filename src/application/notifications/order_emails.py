from application.ports import (
    EmailMessage,
    EmailSender,
    EventHandler,
    EventSubscriber,
)
from application.services.customer_service import CustomerService
from application.services.order_service import OrderService
from domain.ordering import (
    Order,
    OrderApproved,
    OrderCancelled,
    OrderStatus,
    OrderSubmitted,
)


class OrderEmails(EventHandler):
    def __init__(
        self, orders: OrderService, customers: CustomerService, emails: EmailSender
    ) -> None:
        self._orders = orders
        self._customers = customers
        self._emails = emails

    def subscribe_to(self, events: EventSubscriber) -> None:
        events.subscribe(OrderSubmitted, self._on_order_submitted)
        events.subscribe(OrderApproved, self._on_order_approved)
        events.subscribe(OrderCancelled, self._on_order_cancelled)

    def _on_order_submitted(self, event: OrderSubmitted) -> None:
        order = self._orders.get(event.order_id)
        if order.status is not OrderStatus.SUBMITTED:
            return
        customer = self._customers.get(order.customer_id)
        self._emails.send(
            EmailMessage(
                to=customer.email,
                subject=f"Order {order.id} received",
                body=_confirmation_of(order),
            )
        )

    def _on_order_approved(self, event: OrderApproved) -> None:
        order = self._orders.get(event.order_id)
        customer = self._customers.get(order.customer_id)
        self._emails.send(
            EmailMessage(
                to=customer.email,
                subject=f"Order {order.id} approved",
                body=f"Your order {order.id} has been approved.",
            )
        )

    def _on_order_cancelled(self, event: OrderCancelled) -> None:
        order = self._orders.get(event.order_id)
        if order.agreed_price is None:
            return
        customer = self._customers.get(order.customer_id)
        self._emails.send(
            EmailMessage(
                to=customer.email,
                subject=f"Order {order.id} cancelled",
                body=f"Your order {order.id} has been cancelled.",
            )
        )


def _confirmation_of(order: Order) -> str:
    assert order.agreed_price is not None and order.shipping_address is not None
    total = order.agreed_price.total
    address = order.shipping_address
    lines = [f"Thank you for your order {order.id}.", ""]
    for item in order.items:
        line = f"{item.quantity} x {item.product.name}"
        if item.missing_quantity:
            line += f" ({item.missing_quantity} not in stock)"
        lines.append(line)
    lines += [
        "",
        f"Total: {total.amount} {total.currency}",
        f"Shipping to: {address.street}, {address.postal_code} {address.city}, "
        f"{address.country}",
    ]
    return "\n".join(lines)
