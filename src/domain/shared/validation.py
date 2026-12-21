import re
from collections.abc import Callable
from decimal import Decimal

from attrs import Attribute

from domain.shared.errors import BusinessRuleError

_CURRENCY_CODE = re.compile(r"[A-Z]{3}")
_COUNTRY_CODE = re.compile(r"[A-Z]{2}")


def require_text(value: str, name: str) -> None:
    if not value or value != value.strip():
        raise BusinessRuleError(f"{name} must be non-empty text without padding")


def require_positive_quantity(value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise BusinessRuleError(f"quantity must be a positive integer, got {value!r}")


def require_amount(value: Decimal) -> None:
    if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
        raise BusinessRuleError(
            f"amount must be a finite, non-negative decimal, got {value!r}"
        )
    if _decimal_places(value) > 2:
        raise BusinessRuleError(
            f"amount must have at most two decimal places, got {value!r}"
        )


def require_currency_code(value: str) -> None:
    if not _CURRENCY_CODE.fullmatch(value):
        raise BusinessRuleError(
            f"currency must be three uppercase letters, got {value!r}"
        )


def require_country_code(value: str) -> None:
    if not _COUNTRY_CODE.fullmatch(value):
        raise BusinessRuleError(f"country must be two uppercase letters, got {value!r}")


def non_empty_text(name: str) -> Callable[[object, Attribute[str], str], None]:
    def validate(_instance: object, _attribute: Attribute[str], value: str) -> None:
        require_text(value, name)

    return validate


def positive_quantity(
    _instance: object, _attribute: Attribute[int], value: int
) -> None:
    require_positive_quantity(value)


def money_amount(
    _instance: object, _attribute: Attribute[Decimal], value: Decimal
) -> None:
    require_amount(value)


def currency_code(_instance: object, _attribute: Attribute[str], value: str) -> None:
    require_currency_code(value)


def country_code(_instance: object, _attribute: Attribute[str], value: str) -> None:
    require_country_code(value)


def _decimal_places(value: Decimal) -> int:
    exponent = value.normalize().as_tuple().exponent
    return -exponent if isinstance(exponent, int) and exponent < 0 else 0
