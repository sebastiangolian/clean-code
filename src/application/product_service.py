from application.errors import AlreadyExistsError, NotFoundError
from application.repositories import ProductRepository
from domain import Product


def require_product(products: ProductRepository, product_id: str) -> Product:
    product = products.get(product_id)
    if product is None:
        raise NotFoundError(f"product '{product_id}' was not found")
    return product


class ProductService:
    def __init__(self, products: ProductRepository) -> None:
        self._products = products

    def create(self, product: Product) -> Product:
        if self._products.get(product.product_id) is not None:
            raise AlreadyExistsError(f"product '{product.product_id}' already exists")
        self._products.save(product)
        return product

    def get(self, product_id: str) -> Product:
        return require_product(self._products, product_id)
