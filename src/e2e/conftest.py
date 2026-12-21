from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from api import create_app
from api.products.schemas import CreateProductRequest, ManufacturerData
from e2e.client import ApiClient

ACME = ManufacturerData(manufacturer_id="acme", name="Acme Ltd.")
WIDGET = CreateProductRequest(
    product_id="widget",
    name="Widget",
    manufacturer=ACME,
    unit_price=Decimal("40"),
    currency="USD",
)
GADGET = CreateProductRequest(
    product_id="gadget",
    name="Gadget",
    manufacturer=ACME,
    unit_price=Decimal("25"),
    currency="USD",
)


@pytest.fixture
def api() -> ApiClient:
    http = TestClient(create_app())
    http.event_hooks = {"request": [], "response": [_raise_for_error]}
    return ApiClient(http)


def _raise_for_error(response: Response) -> None:
    response.read()
    response.raise_for_status()
