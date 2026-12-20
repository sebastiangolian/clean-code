import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from api import create_app


@pytest.fixture
def api() -> TestClient:
    client = TestClient(create_app())
    client.event_hooks = {"request": [], "response": [_raise_for_error]}
    return client


def _raise_for_error(response: Response) -> None:
    response.read()
    response.raise_for_status()
