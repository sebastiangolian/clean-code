from dataclasses import dataclass

from domain.shared import Money


@dataclass(frozen=True, slots=True)
class PriceBreakdown:
    subtotal: Money
    discount: Money
    total: Money
