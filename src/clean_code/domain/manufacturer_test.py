from typing import Any, cast

import pytest
from pydantic import ValidationError

from clean_code.domain import Manufacturer


@pytest.mark.parametrize(
    ("manufacturer_id", "name"),
    [("acme", "Acme Ltd."), ("  acme-2  ", "  Example Corp  ")],
)
def test_manufacturer_accepts_and_normalizes_valid_data(
    manufacturer_id: str, name: str
) -> None:
    manufacturer = Manufacturer(manufacturer_id=manufacturer_id, name=name)

    assert manufacturer.manufacturer_id == manufacturer_id.strip()
    assert manufacturer.name == name.strip()


@pytest.mark.parametrize("manufacturer_id", ["", " ", "\t\n"])
def test_manufacturer_rejects_empty_identifier(manufacturer_id: str) -> None:
    with pytest.raises(ValidationError, match="manufacturer_id"):
        Manufacturer(manufacturer_id=manufacturer_id, name="Acme")


@pytest.mark.parametrize("name", ["", " ", "\t\n"])
def test_manufacturer_rejects_empty_name(name: str) -> None:
    with pytest.raises(ValueError, match="name"):
        Manufacturer(manufacturer_id="acme", name=name)


@pytest.mark.parametrize(
    ("manufacturer_id", "name"),
    [(1, "Acme"), ("acme", None)],
)
def test_manufacturer_rejects_non_string_fields(
    manufacturer_id: object, name: object
) -> None:
    with pytest.raises(ValidationError):
        Manufacturer(manufacturer_id=cast(Any, manufacturer_id), name=cast(Any, name))


def test_manufacturer_identity_is_based_on_identifier() -> None:
    first = Manufacturer(manufacturer_id="acme", name="Acme Ltd.")
    renamed = Manufacturer(manufacturer_id="acme", name="Acme Incorporated")

    assert first == renamed
    assert hash(first) == hash(renamed)


def test_manufacturer_is_immutable() -> None:
    manufacturer = Manufacturer(manufacturer_id="acme", name="Acme Ltd.")

    with pytest.raises(ValidationError):
        cast(Any, manufacturer).name = "Changed"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"manufacturer_id": "acme"},
        {"name": "Acme"},
        {"manufacturer_id": "acme", "name": "Acme", "region": "EU"},
    ],
)
def test_manufacturer_rejects_missing_or_extra_fields(
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        Manufacturer.model_validate(payload)


def test_manufacturer_model_dump_round_trip() -> None:
    manufacturer = Manufacturer(manufacturer_id=" acme ", name=" Acme Ltd. ")

    assert Manufacturer.model_validate(manufacturer.model_dump()) == manufacturer
