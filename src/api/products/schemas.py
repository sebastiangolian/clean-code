from api.fields import (
    CurrencyCode,
    MoneyAmount,
    NonEmptyText,
    NonNegativeAmount,
    StrictModel,
)
from domain.catalog import Manufacturer, Product
from domain.shared import Money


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
            id=self.product_id,
            name=self.name,
            manufacturer=Manufacturer(
                id=self.manufacturer.manufacturer_id,
                name=self.manufacturer.name,
            ),
            unit_price=Money(amount=self.unit_price, currency=self.currency),
        )


class ProductResponse(StrictModel):
    product_id: str
    name: str
    manufacturer: ManufacturerData
    unit_price: MoneyAmount
    currency: str

    @classmethod
    def from_domain(cls, product: Product) -> ProductResponse:
        return cls(
            product_id=product.id,
            name=product.name,
            manufacturer=ManufacturerData(
                manufacturer_id=product.manufacturer.id,
                name=product.manufacturer.name,
            ),
            unit_price=product.unit_price.amount,
            currency=product.unit_price.currency,
        )
