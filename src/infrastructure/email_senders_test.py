import logging

import pytest

from application import EmailMessage
from domain.customers import Email
from infrastructure import InMemoryEmailSender, LoggingEmailSender

MESSAGE = EmailMessage(
    to=Email("jan@example.com"), subject="Order order-1 received", body="Thanks"
)


def test_in_memory_sender_keeps_sent_messages() -> None:
    sender = InMemoryEmailSender()

    sender.send(MESSAGE)

    assert sender.sent == [MESSAGE]


def test_logging_sender_logs_recipient_and_subject(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.INFO, logger="infrastructure.email_senders"):
        LoggingEmailSender().send(MESSAGE)

    assert "email to jan@example.com: Order order-1 received" in caplog.text
