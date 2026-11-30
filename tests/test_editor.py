"""Profile editor: form validation, create/edit/delete, live preview, re-scoring."""

import re

import pytest
from fastapi.testclient import TestClient
from starlette.datastructures import FormData

from tenders.db import repo
from tenders.pipeline.prefilter import prefilter
from tenders.profile_form import parse_profile_form, preview, slugify
from tenders.services import run_once
from tenders.web.app import create_app

VALID = {
    "name": "ООО «Чистый двор»",
    "niche": "Клининг",
    "okpd2": "81.21\n81.22",
    "keywords": "уборк, клининг",
    "stop_words": "вывоз снега",
    "regions": ["77"],
    "laws": ["44-FZ"],
    "nmck_min": "100 000",
    "nmck_max": "5 000 000",
    "min_days_to_deadline": "3",
    "max_bid_security_percent": "5",
    "max_contract_security_percent": "10",
    "capabilities": "штат 30 уборщиков",
    "score_threshold": "70",
}


def form(**overrides) -> FormData:
    data = {**VALID, **overrides}
    items = []
    for key, value in data.items():
        for item in value if isinstance(value, list) else [value]:
            items.append((key, item))
    return FormData(items)


@pytest.fixture
def client(settings, session_factory, now):
    run_once(settings, session_factory, now)
    with TestClient(create_app(settings, session_factory)) as test_client:
        yield test_client


# --- pure helpers --------------------------------------------------------------------------


def test_slugify_transliterates_and_dedupes():
    assert slugify("ООО «Чистый двор»", set()) == "ooo-chistyy-dvor"
    assert slugify("ООО «Чистый двор»", {"ooo-chistyy-dvor"}) == "ooo-chistyy-dvor-2"
    assert slugify("«»", set()) == "profile"
    assert slugify("New", set()) == "new-2"  # reserved route name


def test_parse_valid_form():
    result = parse_profile_form(form(), "x")
    assert result.errors == {}
    profile = result.profile
    assert profile.okpd2 == ["81.21", "81.22"]
    assert profile.keywords == ["уборк", "клининг"]
    assert profile.nmck_min == 100000 and profile.nmck_max == 5000000
    assert profile.constraints.max_contract_security_percent == 10
    assert profile.laws[0].value == "44-FZ"


def test_parse_reports_field_errors():
    result = parse_profile_form(
        form(name="", okpd2="62.01\nabc", nmck_min="9 000 000", score_threshold="150"), "x"
    )
    assert result.profile is None
    assert set(result.errors) == {"name", "okpd2", "nmck_max", "score_threshold"}
    assert "abc" in result.errors["okpd2"]
    # raw input is kept to re-render the form
    assert result.values["okpd2"] == "62.01\nabc"


def test_preview_matches_prefilter(loaded, now):
    profile = repo.get_profile(loaded, "cleaning")
    tenders = repo.open_tenders(loaded, now)
    result = preview(profile, tenders, now)
    expected = [t for t in tenders if prefilter(t, profile, now).passed]
    assert {t.id for t in result.passed} == {t.id for t in expected}
    assert result.total == 25
    assert dict(result.breakdown)["нет совпадений по ОКПД2 и ключевым словам"] > 10


# --- pages ---------------------------------------------------------------------------------


def test_new_form_prefilled_from_filters(client):
    page = client.get("/profiles/new?q=уборка&regions=77&laws=44-FZ&nmck_min=100000").text
    assert ">уборка</textarea>" in page
    assert re.search(r'value="77" checked', page)
    assert re.search(r'value="44-FZ" checked', page)
    assert 'value="100000"' in page


def test_create_profile_rescored_and_listed(client, session_factory):
    response = client.post("/profiles/new", data=VALID, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/profiles/ooo-chistyy-dvor"
    with session_factory() as session:
        row = repo.get_profile_row(session, "ooo-chistyy-dvor")
        assert row is not None and not repo.is_rescoring(row)
        # background re-score already evaluated the samples for the new profile
        assert repo.get_score(session, "local:SYN-44-0014", "ooo-chistyy-dvor").prefilter_passed
    page = client.get("/profiles/ooo-chistyy-dvor").text
    assert "SYN-44-0014" in page and "SYN-44-0015" not in page  # Moscow region only


def test_create_invalid_rerenders_with_errors(client):
    response = client.post("/profiles/new", data={**VALID, "name": "", "okpd2": "xx"})
    assert response.status_code == 422
    assert "Укажите название компании" in response.text
    assert "Неверный формат кода: xx" in response.text


def test_edit_profile_rescore_only_on_change(client, session_factory):
    page = client.get("/profiles/cleaning/edit").text
    assert "Чистый город" in page and "Сохранить и пересчитать" in page

    with session_factory() as session:
        before = repo.get_profile_row(session, "cleaning").updated_at
        values = {
            "name": "ООО «Чистый город» (демо)",
            "niche": "Клининг",
            "description": "Уборка помещений и прилегающих территорий для учреждений.",
            "okpd2": "81.21\n81.22",
            "keywords": "уборк\nклининг\nсодержанию помещений",
            "stop_words": "вывоз снега\nкоммунальных отходов",
            "regions": ["50", "77"],
            "nmck_min": "100000",
            "nmck_max": "5000000",
            "min_days_to_deadline": "3",
            "max_bid_security_percent": "5",
            "max_contract_security_percent": "10",
            "capabilities": (
                "собственный штат 60 уборщиков\nработа в медицинских учреждениях по СанПиН"
            ),
            "score_threshold": "70",
        }
    assert (
        client.post("/profiles/cleaning/edit", data=values, follow_redirects=False).status_code
        == 303
    )
    with session_factory() as session:
        assert repo.get_profile_row(session, "cleaning").updated_at == before  # unchanged

    client.post("/profiles/cleaning/edit", data={**values, "regions": ["50"]})
    with session_factory() as session:
        row = repo.get_profile_row(session, "cleaning")
        assert row.updated_at != before and not repo.is_rescoring(row)
        assert not repo.get_score(session, "local:SYN-44-0014", "cleaning").prefilter_passed


def test_delete_profile(client):
    response = client.post("/profiles/it-dev/delete", follow_redirects=False)
    assert response.status_code == 303
    assert client.get("/profiles/it-dev").status_code == 404
    assert "Код и Ко" not in client.get("/").text


def test_preview_endpoint(client):
    fragment = client.post("/profiles/preview", data=VALID).text
    assert "Под фильтр подходит" in fragment and "<html" not in fragment
    assert "из 25 открытых" in fragment
    assert "Почему отсеяны остальные" in fragment
    broken = client.post("/profiles/preview", data={**VALID, "okpd2": "zz"}).text
    assert "Исправьте ошибки" in broken


def test_rescore_status_polling(client):
    done = client.get("/profiles/infosec/status").text
    assert "Подборка пересчитана" in done and "every 2s" not in done
    assert client.get("/profiles/nope/status").status_code == 404


def test_preview_works_before_the_name_is_filled(client):
    fragment = client.post("/profiles/preview", data={**VALID, "name": ""}).text
    assert "Под фильтр подходит" in fragment
