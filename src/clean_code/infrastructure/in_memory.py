from clean_code.domain import Order, Product


class InMemoryProductRepository:
    def __init__(self) -> None:
        self._products: dict[str, Product] = {}

    def get(self, product_id: str) -> Product | None:
        return self._products.get(product_id)

    def save(self, product: Product) -> None:
        self._products[product.product_id] = product


class InMemoryOrderRepository:
    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}

    def get(self, order_id: str) -> Order | None:
        order = self._orders.get(order_id)
        return None if order is None else order.model_copy(deep=True)

    def save(self, order: Order) -> None:
        self._orders[order.order_id] = order.model_copy(deep=True)
