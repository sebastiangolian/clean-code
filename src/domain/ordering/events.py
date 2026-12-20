from attrs import frozen

from domain.shared import DomainEvent, Money


@frozen
class OrderSubmitted(DomainEvent):
    order_id: str
    total: Money


@frozen
class OrderApproved(DomainEvent):
    order_id: str


@frozen
class OrderCancelled(DomainEvent):
    order_id: str
