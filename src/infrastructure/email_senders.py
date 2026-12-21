import logging

from application import EmailMessage, EmailSender

logger = logging.getLogger(__name__)


class LoggingEmailSender(EmailSender):
    def send(self, message: EmailMessage) -> None:
        logger.info(f"email to {message.to.value}: {message.subject}")


class InMemoryEmailSender(EmailSender):
    def __init__(self) -> None:
        self.sent: list[EmailMessage] = []

    def send(self, message: EmailMessage) -> None:
        self.sent.append(message)
