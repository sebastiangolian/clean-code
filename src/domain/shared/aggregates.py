from domain.shared.entities import Entity
from domain.shared.events import DomainEvent


class AggregateRoot(Entity):
    __slots__ = ("_pending_events",)
    _pending_events: list[DomainEvent]

    def pull_events(self) -> tuple[DomainEvent, ...]:
        pending = self._pending()
        events = tuple(pending)
        pending.clear()
        return events

    def _record_event(self, event: DomainEvent) -> None:
        self._pending().append(event)

    def _pending(self) -> list[DomainEvent]:
        try:
            return self._pending_events
        except AttributeError:
            events: list[DomainEvent] = []
            object.__setattr__(self, "_pending_events", events)
            return events
