"""Screen 5 "Сопровождение": page, progress, letter, outcome; links from other screens."""

import re

import pytest
from fastapi.testclient import TestClient

from tenders.db import repo
from tenders.services import run_once
from tenders.web.app import create_app

HX = {"HX-Request": "true"}
PAGE = "/tenders/local:19187/support?profile=webstudio"
BASE = "/tenders/local:19187/support"


@pytest.fixture
def client(settings, session_factory, now):
    run_once(settings, session_factory, now)
    with TestClient(create_app(settings, session_factory)) as test_client:
        yield test_client


def test_support_page_has_all_blocks(client):
    page = client.get(PAGE).text
    for block in (
        "Проверка готовности",
        "Чек-лист документов",
        "Последовательность действий",
        "Проверить вручную перед подачей",
        "Черновик сопроводительного письма",
        "Подсказки по заполнению",
        "Решение и результат",
    ):
        assert block in page
    assert "Кому: Частное лицо" in page  # the letter draft
    assert "Напоминание о дедлайне" in page and "03.12.2026" in page
    assert "не гарантирует допуск" in page and "Оригинал закупки" in page


def test_support_needs_a_scored_company(client):
    assert client.get("/tenders/local:19187/support").status_code == 404  # no company chosen
    assert client.get("/tenders/local:19187/support?profile=nope").status_code == 404
    client.get("/companies/webstudio/select")
    assert client.get("/tenders/local:19187/support").status_code == 200  # from the cookie


def test_toggling_items_updates_readiness(client, session_factory):
    page = client.get(PAGE).text
    assert "Выполнено обязательных пунктов: 0 из" in page

    fragment = client.post(
        f"{BASE}/items/portfolio?profile=webstudio", data={"done": "true"}, headers=HX
    ).text
    assert 'id="item-portfolio"' in fragment and "checked" in fragment
    assert 'id="readiness"' in fragment and 'hx-swap-oob="true"' in fragment
    assert "Выполнено обязательных пунктов: 1 из" in fragment
    with session_factory() as session:
        assert repo.get_participation(session, "local:19187", "webstudio").done == ["portfolio"]

    client.post(f"{BASE}/items/portfolio?profile=webstudio", data={}, headers=HX)
    with session_factory() as session:
        assert repo.get_participation(session, "local:19187", "webstudio").done == []
    assert client.post(f"{BASE}/items/nope?profile=webstudio", data={}).status_code == 404


def test_all_items_done_means_ready(client):
    page = client.get(PAGE).text
    for item_id in set(re.findall(r'id="item-([\w-]+)"', page)):
        client.post(f"{BASE}/items/{item_id}?profile=webstudio", data={"done": "true"})
    assert "Все обязательные пункты отмечены" in client.get(PAGE).text


def test_stop_factor_blocks_submission(client):
    page = client.get("/tenders/local:TEST-LIC-01/support?profile=webstudio").text
    assert "Подача не рекомендуется" in page and "лицензия ФСТЭК" in page


def test_letter_save_and_reset(client):
    saved = client.post(
        f"{BASE}/letter?profile=webstudio",
        data={"letter": "Мой вариант письма", "action": "save"},
        headers=HX,
    ).text
    assert "Мой вариант письма" in saved and "Отредактировано вами" in saved
    assert "Мой вариант письма" in client.get(PAGE).text  # survives reload
    reset = client.post(
        f"{BASE}/letter?profile=webstudio", data={"letter": "", "action": "reset"}, headers=HX
    ).text
    assert "Кому: Частное лицо" in reset and "Отредактировано вами" not in reset


def test_outcome_and_feedback(client, session_factory):
    fragment = client.post(
        f"{BASE}/outcome?profile=webstudio",
        data={"outcome": "submitted", "feedback": "успели за 2 дня"},
        headers=HX,
    ).text
    assert "Сохранено" in fragment and 'value="submitted" checked' in fragment
    with session_factory() as session:
        progress = repo.get_participation(session, "local:19187", "webstudio")
        assert (progress.outcome, progress.feedback) == ("submitted", "успели за 2 дня")
    assert (
        client.post(f"{BASE}/outcome?profile=webstudio", data={"outcome": "maybe"}).status_code
        == 422
    )


def test_links_from_analysis_and_feed(client):
    analysis = client.get("/tenders/local:19187?profile=webstudio").text
    assert "Необходимые документы и план участия" in analysis
    assert "/tenders/local:19187/support?profile=webstudio" in analysis
    assert "Анализ выполнен автоматически" in analysis
    feed = client.get("/profiles/webstudio").text
    assert "План участия" in feed


def test_platforms_show_only_relevant(client):
    page = client.get("/profiles/cleaning/platforms").text
    # Workspace and B2B-Center are not relevant to a cleaning company
    assert 'id="platform-workspace"' not in page and 'id="platform-b2b-center"' not in page
    assert "Не показаны как нерелевантные профилю" in page
    assert 'id="platform-eis"' in page


@pytest.fixture
def help_client(settings, session_factory, now):
    from tenders.notify.email import ConsoleSender

    run_once(settings, session_factory, now)
    sender = ConsoleSender()
    with TestClient(create_app(settings, session_factory, sender)) as test_client:
        yield test_client, sender


def test_help_request_goes_to_the_team(help_client, settings):
    client, sender = help_client
    assert "Нужна помощь специалиста" in client.get(PAGE).text
    url = f"{BASE}/help?profile=webstudio"
    data = {"contact": "@founder", "comment": "Подходит ли наш опыт?", "consent": "yes"}
    response = client.post(url, data=data, headers=HX)
    assert response.status_code == 200 and "Заявка отправлена команде" in response.text
    assert len(sender.outbox) == 1
    email = sender.outbox[0]
    assert email.to == settings.team_email and "19187" in email.subject
    assert "Контакт: @founder" in email.text and "Подходит ли наш опыт?" in email.text


def test_help_request_needs_contact_and_consent(help_client):
    client, sender = help_client
    url = f"{BASE}/help?profile=webstudio"
    page = client.post(url, data={"contact": "", "comment": "x"}, headers=HX).text
    assert "Укажите почту или Telegram" in page and "Нужно согласие" in page
    assert not sender.outbox
