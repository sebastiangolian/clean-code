from decimal import Decimal

from api.products.schemas import CreateProductRequest, ManufacturerData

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
