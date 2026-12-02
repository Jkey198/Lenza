"""Email double opt-in, outbox, digest, unsubscribe; Telegram deep link on the site."""

import re

import pytest
from fastapi.testclient import TestClient

from tenders.db import repo
from tenders.notify.email import ConsoleSender, Email
from tenders.notify.emails import normalize_email, send_email_digest, send_pending_emails
from tenders.services import run_once
from tenders.web.app import create_app

SUBSCRIBE = "/profiles/cleaning/notifications/email"


@pytest.fixture
def sender():
    return ConsoleSender()


@pytest.fixture
def client(settings, session_factory, sender):
    settings.telegram_bot_username = "tenders_demo_bot"
    with TestClient(create_app(settings, session_factory, sender)) as test_client:
        yield test_client


def confirm_link(email: Email) -> str:
    return re.search(r"/subscriptions/confirm/[\w-]+", email.text).group()


def test_normalize_email():
    assert normalize_email(" Anna@Example.RU ") == "Anna@example.ru"
    assert normalize_email("no-at-sign") is None
    assert normalize_email("a@b") is None


def test_notifications_page(client):
    page = client.get("/profiles/cleaning/notifications").text
    assert "https://t.me/tenders_demo_bot?start=cleaning" in page
    assert 'name="consent"' in page
    assert client.get("/profiles/nope/notifications").status_code == 404


def test_double_opt_in_flow(client, sender, settings, session_factory, now):
    page = client.post(SUBSCRIBE, data={"email": "anna@example.ru", "consent": "yes"}).text
    assert "отправили на него письмо" in page
    assert len(sender.outbox) == 1 and sender.outbox[0].to == "anna@example.ru"
    assert "Подтвердите подписку" in sender.outbox[0].subject

    # unconfirmed: the pipeline does not enqueue anything for this address
    run_once(settings, session_factory, now)
    assert send_pending_emails(settings, session_factory, sender) == 0

    confirmed = client.get(confirm_link(sender.outbox[0])).text
    assert "Подписка подтверждена" in confirmed

    # new matches after confirmation are delivered
    with session_factory() as session:
        for score in repo.ranked_tenders(session, "cleaning", now):
            score.score.profile_hash = "stale"  # force a fresh evaluation
        session.commit()
    run_once(settings, session_factory, now)
    with session_factory() as session:
        expected = len(repo.ranked_tenders(session, "cleaning", now, min_score=70))
    assert expected and send_pending_emails(settings, session_factory, sender) == expected
    tender_mail = sender.outbox[-1]
    assert re.match(r"\d+/100 · ", tender_mail.subject)
    assert "/tenders/local:SYN-44-001" in tender_mail.text
    assert (
        tender_mail.unsubscribe_url and "/subscriptions/unsubscribe/" in tender_mail.unsubscribe_url
    )
    message = tender_mail.to_message("Tenders <noreply@example.com>")
    assert message["List-Unsubscribe"] == f"<{tender_mail.unsubscribe_url}>"
    # nothing is sent twice
    assert send_pending_emails(settings, session_factory, sender) == 0


def test_same_answer_and_resend_throttle(client, sender):
    data = {"email": "anna@example.ru", "consent": "yes"}
    first = client.post(SUBSCRIBE, data=data).text
    second = client.post(SUBSCRIBE, data=data).text
    assert "отправили на него письмо" in first and "отправили на него письмо" in second
    assert len(sender.outbox) == 1  # resend throttled


def test_validation(client, sender):
    assert client.post(SUBSCRIBE, data={"email": "bad", "consent": "yes"}).status_code == 422
    no_consent = client.post(SUBSCRIBE, data={"email": "anna@example.ru"})
    assert no_consent.status_code == 422 and "согласие" in no_consent.text
    assert sender.outbox == []


def test_unsubscribe_needs_post(client, sender, session_factory):
    client.post(SUBSCRIBE, data={"email": "anna@example.ru", "consent": "yes"})
    token = confirm_link(sender.outbox[0]).rsplit("/", 1)[1]
    client.get(f"/subscriptions/confirm/{token}")

    ask = client.get(f"/subscriptions/unsubscribe/{token}").text
    assert "Отписаться?" in ask
    with session_factory() as session:
        assert repo.get_subscription(session, token) is not None  # GET changes nothing

    gone = client.post(f"/subscriptions/unsubscribe/{token}").text
    assert "Вы отписаны" in gone
    with session_factory() as session:
        assert repo.get_subscription(session, token) is None
    assert client.get("/subscriptions/confirm/nope").status_code == 404


def test_digest_and_html_escaping(settings, session_factory, sender, now):
    run_once(settings, session_factory, now)
    with session_factory() as session:
        repo.subscribe(session, repo.EMAIL, "b@example.ru", "infosec", confirmed=True)
        row = session.get(repo.TenderRow, "local:SYN-44-0001")
        row.title = "<script>alert(1)</script> аудит"
        session.commit()
    assert send_email_digest(settings, session_factory, sender) == 1
    digest = sender.outbox[0]
    assert digest.subject.startswith("Подборка «ООО «Цифровой щит» (демо)»")
    assert "&lt;script&gt;" in digest.html and "<script>" not in digest.html
    assert "/profiles/infosec" in digest.text


def test_bot_sends_only_telegram_channel(settings, session_factory, now):
    import asyncio

    from tenders.bot.main import send_pending

    with session_factory() as session:
        repo.seed_profiles(session, settings.profiles_dir)
        repo.subscribe(session, repo.TELEGRAM, "42", "cleaning", confirmed=True)
        repo.subscribe(session, repo.EMAIL, "a@example.ru", "cleaning", confirmed=True)
        session.commit()
    run_once(settings, session_factory, now)

    class FakeBot:
        def __init__(self):
            self.sent = []

        async def send_message(self, chat_id, text, **kwargs):
            self.sent.append((chat_id, text))

    bot = FakeBot()
    with session_factory() as session:
        expected = len(repo.ranked_tenders(session, "cleaning", now, min_score=70))
    assert expected and asyncio.run(send_pending(bot, settings, session_factory)) == expected
    assert {chat for chat, _ in bot.sent} == {42}
    with session_factory() as session:
        assert len(repo.pending_notifications(session, repo.EMAIL)) == expected
        assert repo.pending_notifications(session, repo.TELEGRAM) == []
