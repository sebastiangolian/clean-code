import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from api import create_app
from e2e.client import ApiClient


@pytest.fixture
def api() -> ApiClient:
    http = TestClient(create_app())
    http.event_hooks = {"request": [], "response": [_raise_for_error]}
    return ApiClient(http)


def _raise_for_error(response: Response) -> None:
    response.read()
    response.raise_for_status()
