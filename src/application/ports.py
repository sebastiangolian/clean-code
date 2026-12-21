from collections.abc import Callable, Iterable
from typing import Protocol

from attrs import frozen

from domain.customers import Email
from domain.shared import DomainEvent


class EventPublisher(Protocol):
    def publish(self, events: Iterable[DomainEvent]) -> None: ...


class EventSubscriber(Protocol):
    def subscribe[E: DomainEvent](
        self, event_type: type[E], handler: Callable[[E], None]
    ) -> None: ...


class EventHandler(Protocol):
    def subscribe_to(self, events: EventSubscriber) -> None: ...


@frozen
class EmailMessage:
    to: Email
    subject: str
    body: str


class EmailSender(Protocol):
    def send(self, message: EmailMessage) -> None: ...
