from domain.shared import DomainEvent, Money


class OrderSubmitted(DomainEvent):
    order_id: str
    total: Money


class OrderApproved(DomainEvent):
    order_id: str


class OrderCancelled(DomainEvent):
    order_id: str
