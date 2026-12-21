from application.errors import AlreadyExistsError
from domain.catalog import Product, ProductRepository
from domain.shared import NotFoundError


class ProductService:
    def __init__(self, products: ProductRepository) -> None:
        self._products = products

    def create(self, product: Product) -> Product:
        if self._products.get(product.id) is not None:
            raise AlreadyExistsError(f"product '{product.id}' already exists")
        self._products.save(product)
        return product

    def get(self, product_id: str) -> Product:
        product = self._products.get(product_id)
        if product is None:
            raise NotFoundError(f"product '{product_id}' was not found")
        return product

    def delete(self, product_id: str) -> None:
        self.get(product_id)
        self._products.delete(product_id)
