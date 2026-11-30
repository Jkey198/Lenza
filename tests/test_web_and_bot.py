import pytest
from fastapi.testclient import TestClient

from tenders.bot.notify import format_digest, format_profiles, format_tender
from tenders.db import repo
from tenders.services import run_once
from tenders.web.app import create_app


@pytest.fixture
def client(settings, session_factory, now):
    run_once(settings, session_factory, now)
    with TestClient(create_app(settings, session_factory)) as test_client:
        yield test_client


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "db": "ok"}


def test_list_page(client):
    page = client.get("/?profile=infosec")
    assert page.status_code == 200
    assert "SYN-44-0001" in page.text
    # rejected tenders are hidden by default and shown on demand
    assert "SYN-44-0005" not in page.text
    assert "SYN-44-0005" in client.get("/?profile=infosec&rejected=true").text


def test_unknown_profile(client):
    assert client.get("/?profile=nope").status_code == 404


def test_tender_card_shows_grounded_summary(client):
    page = client.get("/tenders/local:SYN-44-0001?profile=infosec")
    assert page.status_code == 200
    assert "Выжимка документации" in page.text
    assert "Источник: Техническое задание.md" in page.text
    assert "лицензию ФСТЭК" in page.text


def test_document_download(client):
    response = client.get("/tenders/local:SYN-44-0001/docs/0")
    assert response.status_code == 200
    assert "Техническое задание" in response.text
    assert client.get("/tenders/local:SYN-44-0001/docs/9").status_code == 404


def test_api(client):
    data = client.get("/api/tenders?profile=cleaning").json()
    assert data and data[0]["score"] >= data[-1]["score"]


def test_bot_messages_escape_html(session_factory, settings, profiles, now):
    run_once(settings, session_factory, now)
    profile = next(p for p in profiles if p.id == "infosec")
    with session_factory() as session:
        items = repo.ranked_tenders(session, "infosec", now, min_score=70)
    item = items[0]
    item.tender.title = "<script>x</script>"

    text = format_tender(item, profile, "http://localhost:8000", now)
    assert "&lt;script&gt;" in text and "<script>" not in text
    assert "/tenders/local:SYN-44-0001?profile=infosec" in text

    digest = format_digest(items, profile, "http://x", now)
    assert digest.count("Карточка и выжимка") == len(items)
    assert "нет" in format_digest([], profile, "http://x", now)
    assert "🔔" in format_profiles(profiles, {"infosec"})
