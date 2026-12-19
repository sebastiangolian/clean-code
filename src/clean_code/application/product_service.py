from clean_code.application.errors import AlreadyExistsError, NotFoundError
from clean_code.application.repositories import ProductRepository
from clean_code.domain import Product


class ProductService:
    def __init__(self, products: ProductRepository) -> None:
        self._products = products

    def create(self, product: Product) -> Product:
        if self._products.get(product.product_id) is not None:
            raise AlreadyExistsError(f"product '{product.product_id}' already exists")
        self._products.save(product)
        return product

    def get(self, product_id: str) -> Product:
        product = self._products.get(product_id)
        if product is None:
            raise NotFoundError(f"product '{product_id}' was not found")
        return product
