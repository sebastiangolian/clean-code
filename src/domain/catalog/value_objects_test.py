import pytest

from domain.catalog import Manufacturer
from domain.shared import BusinessRuleError


@pytest.mark.parametrize(("manufacturer_id", "name"), [("", "Acme"), ("acme", " ")])
def test_manufacturer_rejects_invalid_text(manufacturer_id: str, name: str) -> None:
    with pytest.raises(BusinessRuleError):
        Manufacturer(id=manufacturer_id, name=name)


def test_manufacturer_is_compared_by_value() -> None:
    assert Manufacturer(id="acme", name="Acme") == Manufacturer(id="acme", name="Acme")
    assert Manufacturer(id="acme", name="Acme") != Manufacturer(id="acme", name="ACME")
