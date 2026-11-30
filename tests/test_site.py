"""Site pages: dashboard, profile selection with filters, all tenders, HTMX fragments."""

import pytest
from fastapi.testclient import TestClient

from tenders.services import run_once
from tenders.web.app import create_app

HX = {"HX-Request": "true"}


@pytest.fixture
def client(settings, session_factory, now):
    run_once(settings, session_factory, now)
    with TestClient(create_app(settings, session_factory)) as test_client:
        yield test_client


def test_dashboard_lists_profiles_with_counts(client):
    page = client.get("/")
    assert page.status_code == 200
    for name in ("Цифровой щит", "Код и Ко", "Чистый город", "Кадр"):
        assert name in page.text
    assert "Открытых закупок в базе: 25" in page.text
    assert "SYN" not in page.text or "/tenders/local:SYN-44-0001?profile=infosec" in page.text


def test_legacy_list_url_redirects(client):
    response = client.get("/?profile=infosec&rejected=true", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/profiles/infosec?include_rejected=true"


def test_profile_page_full_and_fragment(client):
    full = client.get("/profiles/infosec")
    assert full.status_code == 200
    assert '<form id="filters"' in full.text and '<div id="results">' in full.text

    fragment = client.get("/profiles/infosec?q=аттестация", headers=HX)
    assert fragment.text.lstrip().startswith("{#") or fragment.text.lstrip().startswith(
        "<div id=\"results\">"
    )
    assert "<html" not in fragment.text and '<form id="filters"' not in fragment.text
    assert "SYN-44-0002" in fragment.text and "SYN-44-0001" not in fragment.text
    assert fragment.headers["vary"] == "HX-Request"


def test_history_restore_gets_full_page(client):
    headers = {**HX, "HX-History-Restore-Request": "true"}
    assert "<html" in client.get("/profiles/infosec", headers=headers).text


def test_profile_filters_and_badges(client):
    rejected = client.get("/profiles/infosec?include_rejected=true", headers=HX).text
    assert "Отсеяно префильтром" in rejected and "Найдено: 25" in rejected
    high = client.get("/profiles/infosec?min_score=90", headers=HX).text
    assert "Найдено: 1" in high and "SYN-44-0001" in high


def test_new_badges_reset_after_visit(client):
    first = client.get("/profiles/cleaning").text
    assert "новая" in first  # never visited: everything is new
    second = client.get("/profiles/cleaning").text
    assert 'class="tag new"' not in second


def test_invalid_filters_are_ignored_not_fatal(client):
    page = client.get("/profiles/infosec?min_score=abc&nmck_min=&laws=44-FZ", headers=HX)
    assert page.status_code == 200
    assert "Проигнорированы неверные фильтры: min_score" in page.text


def test_unknown_profile_404(client):
    assert client.get("/profiles/nope").status_code == 404


def test_all_tenders_page(client):
    page = client.get("/tenders?regions=78&regions=66")
    assert page.status_code == 200
    assert "Найдено: 3" in page.text
    # no scores without a profile
    assert 'class="score' not in page.text
    # "create profile from filters" carries the filters over
    assert "/profiles/new?regions=78&amp;regions=66" in page.text


def test_money_with_spaces_and_pagination(client):
    page = client.get("/tenders?nmck_min=5 000 000&sort=nmck", headers=HX).text
    assert "Найдено: 6" in page
    paged = client.get("/tenders?per_page=10&sort=deadline", headers=HX).text
    assert "страница 1 из 3" in paged and "page=2" in paged


def test_card_with_and_without_profile(client):
    anonymous = client.get("/tenders/local:SYN-44-0001").text
    assert "Выберите профиль вверху" in anonymous and "Выжимка документации" in anonymous
    scored = client.get("/tenders/local:SYN-44-0001?profile=infosec").text
    assert "Соответствие профилю" in scored
    assert client.get("/tenders/local:SYN-44-0001?profile=nope").status_code == 404


def test_api_filters_and_total(client):
    response = client.get("/api/tenders?profile=infosec&min_score=70")
    assert response.headers["x-total-count"] == "4"
    assert all(item["score"] >= 70 for item in response.json())
    assert client.get("/api/tenders?min_score=abc").status_code == 422
    assert client.get("/api/tenders?profile=nope").status_code == 404


def test_static_htmx_is_served(client):
    response = client.get("/static/htmx-2.0.4.min.js")
    assert response.status_code == 200 and response.text.startswith("var htmx=")
