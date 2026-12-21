import pytest
from fastapi.testclient import TestClient

from api import create_app
from infrastructure import InMemoryCustomerRepository, InMemoryOrderRepository


@pytest.fixture
def client(
    order_repository: InMemoryOrderRepository,
    customer_repository: InMemoryCustomerRepository,
) -> TestClient:
    return TestClient(
        create_app(orders=order_repository, customers=customer_repository)
    )
