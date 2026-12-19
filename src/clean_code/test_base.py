import pytest
from pydantic import ValidationError

from clean_code.base import DomainModel, MutableDomainModel


class FrozenExample(DomainModel):
    value: str


class MutableExample(MutableDomainModel):
    value: str


def test_domain_model_strips_whitespace_and_is_frozen() -> None:
    model = FrozenExample(value="  value  ")

    assert model.value == "value"

    with pytest.raises(ValidationError):
        model.value = "changed"


def test_domain_model_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        FrozenExample(value="value", unexpected=True)


def test_mutable_domain_model_validates_assignment() -> None:
    model = MutableExample(value="value")

    model.value = "  changed  "

    assert model.value == "changed"

    with pytest.raises(ValidationError):
        model.value = 123


def test_mutable_domain_model_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        MutableExample(value="value", unexpected=True)


def test_domain_model_rejects_missing_fields() -> None:
    with pytest.raises(ValidationError):
        FrozenExample.model_validate({})


def test_domain_model_rejects_invalid_assignment_without_changing_value() -> None:
    model = MutableExample(value="initial")

    with pytest.raises(ValidationError):
        model.value = 123  # type: ignore[assignment]

    assert model.value == "initial"
