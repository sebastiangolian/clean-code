import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from api import create_app
from e2e.client import ApiClient
from infrastructure import InMemoryEmailSender


@pytest.fixture
def emails() -> InMemoryEmailSender:
    return InMemoryEmailSender()


@pytest.fixture
def api(emails: InMemoryEmailSender) -> ApiClient:
    http = TestClient(create_app(email_sender=emails))
    http.event_hooks = {"request": [], "response": [_raise_for_error]}
    return ApiClient(http)


def _raise_for_error(response: Response) -> None:
    response.read()
    response.raise_for_status()
