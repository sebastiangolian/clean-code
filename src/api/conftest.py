import pytest
from fastapi.testclient import TestClient

from api import create_app
from infrastructure import InMemoryOrderRepository


@pytest.fixture
def client(order_repository: InMemoryOrderRepository) -> TestClient:
    return TestClient(create_app(orders=order_repository))
