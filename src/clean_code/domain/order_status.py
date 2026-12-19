
from enum import StrEnum


class OrderStatus(StrEnum):

    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    CANCELLED = "cancelled"
