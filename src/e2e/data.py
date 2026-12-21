from decimal import Decimal

from api.customers.schemas import AddressData, RegisterCustomerRequest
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
HOME = AddressData(
    street="Main Street 1", city="Springfield", postal_code="12345", country="US"
)
NEW_HOME = AddressData(
    street="Oak Avenue 7", city="Shelbyville", postal_code="54321", country="US"
)
JAN = RegisterCustomerRequest(
    name="Jan Kowalski", email="jan@example.com", shipping_address=HOME
)
