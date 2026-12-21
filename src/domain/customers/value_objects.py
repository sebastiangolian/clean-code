import re
from enum import StrEnum

from attrs import Attribute, field, frozen

from domain.shared import BusinessRuleError

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class CustomerStatus(StrEnum):
    ACTIVE = "active"
    BLOCKED = "blocked"


def _lowercase(value: str) -> str:
    return value.lower()


def _email_address(_instance: object, _attribute: Attribute[str], value: str) -> None:
    if not _EMAIL.fullmatch(value):
        raise BusinessRuleError(f"email must look like name@example.com, got {value!r}")


@frozen
class Email:
    value: str = field(converter=_lowercase, validator=_email_address)
