"""Site: home, company feed, platforms, analysis page, all tenders, API, bot formatting."""

import pytest
from fastapi.testclient import TestClient

from tenders.bot.notify import format_digest, format_profiles, format_tender
from tenders.db import repo
from tenders.services import run_once
from tenders.web.app import create_app

HX = {"HX-Request": "true"}


@pytest.fixture
def client(settings, session_factory, now):
    run_once(settings, session_factory, now)
    with TestClient(create_app(settings, session_factory)) as test_client:
        yield test_client


@pytest.fixture
def ws(client):
    """Browser that works for the WebStudio demo company."""
    client.get("/companies/webstudio/select")
    return client


def test_health_and_static(client):
    assert client.get("/health").json() == {"status": "ok", "db": "ok"}
    assert client.get("/static/htmx-2.0.4.min.js").text.startswith("var htmx=")


def test_home_without_company_explains_the_flow(client):
    page = client.get("/").text
    assert "Создать профиль компании" in page and "Выберите площадки" in page
    assert "WebStudio (демо)" in page


def test_selecting_a_company_sets_navigation(client):
    response = client.get("/companies/webstudio/select", follow_redirects=False)
    assert response.status_code == 303 and response.cookies.get("company") == "webstudio"
    home = client.get("/").text
    for item in ("Профиль компании", "Мои площадки", "Подходящие тендеры", "Избранное"):
        assert item in home
    assert "/profiles/webstudio/platforms" in home


def test_legacy_list_url_redirects(client):
    response = client.get("/?profile=infosec&rejected=true", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/profiles/infosec?include_rejected=true"


def test_feed_header_counts_and_order(ws):
    page = ws.get("/profiles/webstudio").text
    assert "Подобрано для вашей компании" in page
    assert "высокое соответствие" in page and "с потенциальными ограничениями" in page
    assert "последнее обновление" in page
    # best matches first, then "Проверить"; "Не подходит" hidden by default
    assert page.index("Разработка MVP геосервиса") < page.index(
        "Создать сайт услуг агроконсалтинга"
    )
    assert "TEST-LIC-01" not in page and "Подробнее" in page


def test_feed_filters_return_fragments(ws):
    fragment = ws.get("/profiles/webstudio?verdicts=no", headers=HX).text
    assert "<html" not in fragment and "[Тестовая]" in fragment and "Стоп-фактор" in fragment
    workspace = ws.get("/profiles/webstudio?platforms=workspace", headers=HX).text
    assert "Найдено: 4" in workspace and "B2B-Center ·" not in workspace
    budget = ws.get("/profiles/webstudio?nmck_min=400 000&nmck_max=500 000", headers=HX).text
    assert "геосервиса" in budget and "Программное обеспечение для компании" not in budget
    remote = ws.get("/profiles/webstudio?geo=moscow", headers=HX)
    assert remote.status_code == 200 and remote.headers["vary"] == "HX-Request"
    assert ws.get("/profiles/webstudio?min_score=abc", headers=HX).status_code == 200


def test_history_restore_gets_full_page(ws):
    headers = {**HX, "HX-History-Restore-Request": "true"}
    assert "<html" in ws.get("/profiles/webstudio", headers=headers).text


def test_sources_drive_the_feed(ws, session_factory):
    page = ws.get("/profiles/webstudio/platforms").text
    assert "Рекомендуем" in page and "Почему подходит вашей компании" in page
    # Workspace is recommended first for a web studio
    assert page.index("Workspace") < page.index("Фабрикант")

    card = ws.post("/profiles/webstudio/sources/workspace", data={"selected": "true"}, headers=HX)
    assert "В моих источниках" in card.text and 'hx-swap-oob="true"' in card.text
    with session_factory() as session:
        assert repo.get_sources(session, "webstudio") == ["workspace"]

    feed = ws.get("/profiles/webstudio").text
    assert "источники: Workspace" in feed
    assert "Электронное издательство" not in feed  # a B2B-Center tender

    ws.post("/profiles/webstudio/sources/workspace", data={"selected": "false"})
    with session_factory() as session:
        assert repo.get_sources(session, "webstudio") == []
    assert ws.post("/profiles/webstudio/sources/nope", data={}).status_code == 404


def test_analysis_page_explains_the_score(ws):
    page = ws.get("/tenders/local:19187").text
    assert "Из чего сложился балл" in page
    for label in ("Соответствие специализации", "Технические компетенции", "Соответствие бюджету"):
        assert label in page
    assert "Подтверждения" in page and "Страница тендера на Workspace" in page
    assert "Открыть на площадке" in page and "реальная закупка" in page


def test_analysis_shows_stop_factor_table(ws):
    page = ws.get("/tenders/local:TEST-LIC-01").text
    assert "Не подходит" in page and "Стоп-фактор" in page
    assert "Лицензия ФСТЭК" in page and "тестовая закупка" in page


def test_opening_analysis_marks_viewed(ws):
    assert "tag new" in ws.get("/profiles/webstudio?q=геосервис", headers=HX).text
    ws.get("/tenders/local:19187")
    assert "tag new" not in ws.get("/profiles/webstudio?q=геосервис", headers=HX).text
    viewed = ws.get("/profiles/webstudio?statuses=viewed", headers=HX).text
    assert "геосервиса" in viewed and "Найдено: 1" in viewed


def test_analysis_without_company(client):
    page = client.get("/tenders/local:19187").text
    assert "Выберите компанию вверху" in page
    assert client.get("/tenders/local:19187?profile=nope").status_code == 404


def test_all_tenders_page(client):
    page = client.get("/tenders?platforms=workspace").text
    assert "Найдено: 4" in page and 'class="match' not in page
    assert "Создать профиль из этих фильтров" in page
    paged = client.get("/tenders?per_page=10&sort=deadline", headers=HX).text
    assert "страница 1 из" in paged and "page=2" in paged


def test_document_download(client):
    response = client.get("/tenders/local:SYN-44-0001/docs/0")
    assert response.status_code == 200 and "Техническое задание" in response.text
    assert client.get("/tenders/local:SYN-44-0001/docs/9").status_code == 404


def test_api(client):
    response = client.get("/api/tenders?profile=webstudio&verdicts=fit")
    assert response.headers["x-total-count"] == "2"
    assert {item["tender"]["number"] for item in response.json()} == {"19187", "19202"}
    assert client.get("/api/tenders?min_score=abc").status_code == 422
    assert client.get("/api/tenders?profile=nope").status_code == 404


def test_bot_messages_escape_html(session_factory, settings, profiles, now):
    run_once(settings, session_factory, now)
    profile = next(p for p in profiles if p.id == "webstudio")
    with session_factory() as session:
        items = repo.ranked_tenders(session, "webstudio", now, min_score=70)
    item = items[0]
    item.tender.title = "<script>x</script>"

    text = format_tender(item, profile, "http://localhost:8000", now)
    assert "&lt;script&gt;" in text and "<script>" not in text
    assert f"/tenders/{item.tender.id}?profile=webstudio" in text

    no_deadline = next(i for i in items if i.tender.deadline_at is None)
    assert "срок не указан" in format_tender(no_deadline, profile, "http://x", now)

    digest = format_digest(items, profile, "http://x", now)
    assert digest.count("Карточка и выжимка") == len(items)
    assert "нет" in format_digest([], profile, "http://x", now)
    assert "🔔" in format_profiles(profiles, {"webstudio"})


def test_pricing_is_a_labelled_hypothesis(client):
    page = client.get("/pricing").text
    for name, price in (
        ("Basic", "1 490 ₽"),
        ("AI Pro", "2 990 ₽"),
        ("Сопровождение заявки", "4 990 ₽"),
        ("Выход на рынок", "24 990 ₽"),
    ):
        assert name in page and price in page
    assert "не оферта" in page and "пока нет" in page and "есть в прототипе" in page
    assert 'href="/pricing"' in client.get("/").text
