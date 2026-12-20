from dataclasses import dataclass
from typing import Any, cast

import pytest

from domain.shared import Entity


@dataclass(frozen=True, eq=False)
class Thing(Entity):
    thing_id: str
    name: str = ""

    def _identity(self) -> object:
        return self.thing_id


@dataclass(frozen=True, eq=False)
class OtherThing(Entity):
    thing_id: str

    def _identity(self) -> object:
        return self.thing_id


def test_entities_are_equal_by_identity() -> None:
    first = Thing(thing_id="1", name="First")
    renamed = Thing(thing_id="1", name="Renamed")

    assert first == renamed
    assert hash(first) == hash(renamed)
    assert first != Thing(thing_id="2", name="First")


def test_entities_of_different_types_are_not_equal() -> None:
    assert Thing(thing_id="1") != OtherThing(thing_id="1")


def test_entity_requires_identity() -> None:
    class NoIdentity(Entity):
        pass

    with pytest.raises(TypeError, match="abstract"):
        cast(Any, NoIdentity)()
