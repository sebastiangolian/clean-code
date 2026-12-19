from decimal import Decimal

from base import StrictModel
from domain import Manufacturer, Money, Product
from domain.types import CurrencyCode, NonEmptyText, NonNegativeAmount


class ManufacturerData(StrictModel):
    manufacturer_id: NonEmptyText
    name: NonEmptyText


class CreateProductRequest(StrictModel):
    product_id: NonEmptyText
    name: NonEmptyText
    manufacturer: ManufacturerData
    unit_price: NonNegativeAmount
    currency: CurrencyCode

    def to_domain(self) -> Product:
        return Product(
            product_id=self.product_id,
            name=self.name,
            manufacturer=Manufacturer(
                manufacturer_id=self.manufacturer.manufacturer_id,
                name=self.manufacturer.name,
            ),
            price=Money(amount=self.unit_price, currency=self.currency),
        )


class ProductResponse(StrictModel):
    product_id: str
    name: str
    manufacturer: ManufacturerData
    unit_price: Decimal
    currency: str

    @classmethod
    def from_domain(cls, product: Product) -> ProductResponse:
        return cls(
            product_id=product.product_id,
            name=product.name,
            manufacturer=ManufacturerData(
                manufacturer_id=product.manufacturer.manufacturer_id,
                name=product.manufacturer.name,
            ),
            unit_price=product.price.amount,
            currency=product.price.currency,
        )
