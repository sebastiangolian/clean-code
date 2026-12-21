import pytest

from domain.customers import Email
from domain.shared import BusinessRuleError


def test_email_is_stored_in_lowercase() -> None:
    assert Email("Jan@Example.COM") == Email("jan@example.com")


@pytest.mark.parametrize("value", ["", "jan", "jan@example", "jan @example.com"])
def test_email_rejects_invalid_address(value: str) -> None:
    with pytest.raises(BusinessRuleError, match="email"):
        Email(value)
