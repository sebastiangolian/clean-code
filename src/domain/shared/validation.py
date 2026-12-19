import re
from decimal import Decimal

from domain.shared.errors import BusinessRuleError

_CURRENCY_CODE = re.compile(r"[A-Z]{3}")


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


def require_currency_code(value: str) -> None:
    if not _CURRENCY_CODE.fullmatch(value):
        raise BusinessRuleError(
            f"currency must be three uppercase letters, got {value!r}"
        )
