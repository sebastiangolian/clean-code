"""Lifecycle states for an order."""

from enum import StrEnum


class OrderStatus(StrEnum):
    """Supported order lifecycle states."""

    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    CANCELLED = "cancelled"
