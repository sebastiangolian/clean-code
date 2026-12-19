from dataclasses import dataclass

from domain.shared import DomainEvent, Money


@dataclass(frozen=True, slots=True)
class OrderSubmitted(DomainEvent):
    order_id: str
    total: Money


@dataclass(frozen=True, slots=True)
class OrderApproved(DomainEvent):
    order_id: str


@dataclass(frozen=True, slots=True)
class OrderCancelled(DomainEvent):
    order_id: str
