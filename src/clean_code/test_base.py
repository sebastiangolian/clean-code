from typing import Any, cast

import pytest
from pydantic import ValidationError

from clean_code.base import DomainModel, Entity, MutableDomainModel


class FrozenExample(DomainModel):
    value: str


class MutableExample(MutableDomainModel):
    value: str


class FirstEntity(Entity):
    entity_id: str
    name: str

    def _identity(self) -> object:
        return self.entity_id


class SecondEntity(Entity):
    entity_id: str

    def _identity(self) -> object:
        return self.entity_id


def test_domain_model_strips_whitespace_and_is_frozen() -> None:
    model = FrozenExample(value="  value  ")

    assert model.value == "value"

    with pytest.raises(ValidationError):
        model.value = "changed"


def test_domain_model_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        cast(Any, FrozenExample)(value="value", unexpected=True)


def test_mutable_domain_model_validates_assignment() -> None:
    model = MutableExample(value="value")

    model.value = "  changed  "

    assert model.value == "changed"

    with pytest.raises(ValidationError):
        cast(Any, model).value = 123


def test_mutable_domain_model_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        cast(Any, MutableExample)(value="value", unexpected=True)


def test_domain_model_rejects_missing_fields() -> None:
    with pytest.raises(ValidationError):
        FrozenExample.model_validate({})


def test_domain_model_rejects_invalid_assignment_without_changing_value() -> None:
    model = MutableExample(value="initial")

    with pytest.raises(ValidationError):
        cast(Any, model).value = 123

    assert model.value == "initial"


def test_entities_with_same_identity_are_equal_and_share_hash() -> None:
    first = FirstEntity(entity_id="id-1", name="First")
    renamed = FirstEntity(entity_id="id-1", name="Renamed")

    assert first == renamed
    assert hash(first) == hash(renamed)


def test_entities_with_different_identity_are_not_equal() -> None:
    assert FirstEntity(entity_id="id-1", name="Same") != FirstEntity(
        entity_id="id-2", name="Same"
    )


def test_entities_of_different_types_are_not_equal() -> None:
    first = FirstEntity(entity_id="id-1", name="First")
    second = SecondEntity(entity_id="id-1")

    assert first != second
    assert hash(first) != hash(second)


def test_entity_is_not_equal_to_non_entity() -> None:
    assert FirstEntity(entity_id="id-1", name="First") != "id-1"


def test_entity_requires_identity_implementation() -> None:
    class MissingIdentity(Entity):
        entity_id: str

    with pytest.raises(TypeError, match="abstract"):
        cast(Any, MissingIdentity)(entity_id="id-1")
