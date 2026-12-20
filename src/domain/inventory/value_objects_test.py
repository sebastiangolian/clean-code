import pytest

from domain.inventory import StockRequest
from domain.shared import BusinessRuleError


@pytest.mark.parametrize(
    ("product_id", "quantity", "message"),
    [("", 1, "product id"), ("widget", 0, "quantity")],
)
def test_stock_request_rejects_invalid_values(
    product_id: str, quantity: int, message: str
) -> None:
    with pytest.raises(BusinessRuleError, match=message):
        StockRequest(product_id=product_id, quantity=quantity)
