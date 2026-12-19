from collections.abc import Iterable
from typing import Protocol

from domain.shared import DomainEvent


class EventPublisher(Protocol):
    def publish(self, events: Iterable[DomainEvent]) -> None: ...
