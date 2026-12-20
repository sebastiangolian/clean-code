from dataclasses import dataclass

from domain.shared import AggregateRoot, DomainEvent


@dataclass(frozen=True, slots=True)
class Renamed(DomainEvent):
    name: str


@dataclass(frozen=True, eq=False, slots=True)
class Thing(AggregateRoot):
    id: str
    name: str

    def rename(self, name: str) -> None:
        self._record_event(Renamed(name=name))

    def _identity(self) -> object:
        return self.id


def test_new_aggregate_has_no_events() -> None:
    assert Thing(id="1", name="First").pull_events() == ()


def test_pull_events_returns_recorded_events_once() -> None:
    thing = Thing(id="1", name="First")
    thing.rename("Second")
    thing.rename("Third")

    assert thing.pull_events() == (Renamed(name="Second"), Renamed(name="Third"))
    assert thing.pull_events() == ()


def test_recorded_events_do_not_affect_identity() -> None:
    thing = Thing(id="1", name="First")
    thing.rename("Second")

    assert thing == Thing(id="1", name="First")
