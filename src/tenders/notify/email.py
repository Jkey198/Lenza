"""Email senders: console (dev/tests) and SMTP. Messages are built in notify/emails.py."""

import logging
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Protocol

from tenders.config import Settings

log = logging.getLogger(__name__)


@dataclass
class Email:
    to: str
    subject: str
    text: str
    html: str
    unsubscribe_url: str | None = None

    def to_message(self, sender: str) -> EmailMessage:
        message = EmailMessage()
        message["From"] = sender
        message["To"] = self.to
        # EmailMessage rejects CR/LF in headers; titles are flattened anyway
        message["Subject"] = " ".join(self.subject.split())
        if self.unsubscribe_url:
            message["List-Unsubscribe"] = f"<{self.unsubscribe_url}>"
        message.set_content(self.text)
        message.add_alternative(self.html, subtype="html")
        return message


class EmailSender(Protocol):
    def send(self, email: Email) -> None: ...


@dataclass
class ConsoleSender:
    """Logs instead of sending; keeps messages in memory for tests and local demos."""

    sender: str = "Tenders <noreply@localhost>"
    outbox: list[Email] = field(default_factory=list)

    def send(self, email: Email) -> None:
        self.outbox.append(email)
        log.info("email to %s: %s\n%s", email.to, email.subject, email.text)


@dataclass
class SmtpSender:
    host: str
    port: int
    user: str
    password: str
    sender: str
    starttls: bool = True

    def send(self, email: Email) -> None:
        with smtplib.SMTP(self.host, self.port, timeout=30) as smtp:
            if self.starttls:
                smtp.starttls(context=ssl.create_default_context())
            if self.user:
                smtp.login(self.user, self.password)
            smtp.send_message(email.to_message(self.sender))


def make_sender(settings: Settings) -> EmailSender:
    if settings.email_backend == "smtp":
        if not settings.smtp_host:
            raise ValueError("EMAIL_BACKEND=smtp requires SMTP_HOST")
        return SmtpSender(
            settings.smtp_host,
            settings.smtp_port,
            settings.smtp_user,
            settings.smtp_password,
            settings.email_from,
            settings.smtp_starttls,
        )
    return ConsoleSender(settings.email_from)
