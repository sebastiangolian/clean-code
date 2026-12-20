from domain.ordering import OrderApproved, OrderCancelled
from domain.shared import DomainEvent
from infrastructure import InMemoryEventBus


def test_event_bus_dispatches_by_event_type() -> None:
    bus = InMemoryEventBus()
    approved: list[OrderApproved] = []
    everything: list[DomainEvent] = []
    bus.subscribe(OrderApproved, approved.append)
    bus.subscribe(DomainEvent, everything.append)
    events = [OrderApproved(order_id="1"), OrderCancelled(order_id="2")]

    bus.publish(events)

    assert approved == [OrderApproved(order_id="1")]
    assert everything == events
