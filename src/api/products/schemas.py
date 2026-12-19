from decimal import Decimal

from base import DomainModel
from domain import Manufacturer, Product
from domain.types import CurrencyCode, NonEmptyText, NonNegativeAmount


class ManufacturerData(DomainModel):
    manufacturer_id: NonEmptyText
    name: NonEmptyText


class CreateProductRequest(DomainModel):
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
            unit_price=self.unit_price,
            currency=self.currency,
        )


class ProductResponse(DomainModel):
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
            unit_price=product.unit_price,
            currency=product.currency,
        )
