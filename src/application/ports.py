from collections.abc import Callable, Iterable
from typing import Protocol

from domain.shared import DomainEvent


class EventPublisher(Protocol):
    def publish(self, events: Iterable[DomainEvent]) -> None: ...


class EventSubscriber(Protocol):
    def subscribe[E: DomainEvent](
        self, event_type: type[E], handler: Callable[[E], None]
    ) -> None: ...
