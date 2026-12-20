from collections.abc import Callable, Iterable
from typing import Any

from application import EventPublisher, EventSubscriber
from domain.shared import DomainEvent


class InMemoryEventBus(EventPublisher, EventSubscriber):
    def __init__(self) -> None:
        self._handlers: list[tuple[type[DomainEvent], Callable[[Any], None]]] = []

    def subscribe[E: DomainEvent](
        self, event_type: type[E], handler: Callable[[E], None]
    ) -> None:
        self._handlers.append((event_type, handler))

    def publish(self, events: Iterable[DomainEvent]) -> None:
        for event in events:
            for event_type, handler in self._handlers:
                if isinstance(event, event_type):
                    handler(event)
