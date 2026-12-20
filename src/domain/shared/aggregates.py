from typing import Self

from domain.shared.entities import Entity
from domain.shared.events import DomainEvent


class AggregateRoot(Entity):
    __slots__ = ("_pending_events",)
    _pending_events: list[DomainEvent]

    def __new__(cls, *args: object, **kwargs: object) -> Self:
        instance = super().__new__(cls)
        object.__setattr__(instance, "_pending_events", [])
        return instance

    def pull_events(self) -> tuple[DomainEvent, ...]:
        events = tuple(self._pending_events)
        self._pending_events.clear()
        return events

    def _record_event(self, event: DomainEvent) -> None:
        self._pending_events.append(event)
