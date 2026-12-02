"""Company profile editor: four blocks, validation, onboarding, live preview, re-scoring."""

import re

import pytest
from fastapi.testclient import TestClient
from starlette.datastructures import FormData

from tenders.db import repo
from tenders.matching import match
from tenders.profile_form import parse_profile_form, preview, profile_to_values, slugify
from tenders.services import run_once
from tenders.web.app import create_app

VALID = {
    # 1. main info
    "name": "ООО «Чистый двор»",
    "industry": "IT",
    "niche": "Веб-разработка",
    "description": "Сайты и CRM",
    # 2. competences
    "services": "Сайты\nCRM\nВеб-приложения",
    "technologies": "Python, JavaScript, React",
    "experience_years": "3",
    "portfolio": "10 сайтов",
    # 3. capacity
    "regions": ["77"],
    "remote_ok": "yes",
    "nmck_min": "100 000",
    "nmck_max": "1 500 000",
    "employees": "8",
    "resources": "4 разработчика",
    "customer_types": ["commercial", "gov"],
    # 4. limitations
    "licenses": "",
    "max_bid_security_percent": "5",
    "max_contract_security_percent": "30",
    "min_days_to_deadline": "3",
    "unacceptable_conditions": "круглосуточно",
    "score_threshold": "70",
}


def form(**overrides) -> FormData:
    data = {**VALID, **overrides}
    items = []
    for key, value in data.items():
        for item in value if isinstance(value, list) else [value]:
            items.append((key, item))
    return FormData(items)


def as_form_data(values: dict) -> dict:
    """What a browser posts for these editor values (unchecked boxes are not sent)."""
    data = {}
    for key, value in values.items():
        if value is True:
            data[key] = "yes"
        elif value is not False:
            data[key] = value
    return data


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


def test_parse_valid_form_with_four_blocks():
    result = parse_profile_form(form(), "x")
    assert result.errors == {}
    profile = result.profile
    assert (profile.industry, profile.niche) == ("IT", "Веб-разработка")
    assert profile.services == ["Сайты", "CRM", "Веб-приложения"]
    assert profile.technologies == ["Python", "JavaScript", "React"]
    assert profile.experience_years == 3 and profile.employees == 8
    assert profile.remote_ok and profile.customer_types == ["commercial", "gov"]
    assert profile.nmck_min == 100000 and profile.nmck_max == 1500000
    assert profile.unacceptable_conditions == ["круглосуточно"]
    assert not profile.requires_advance


def test_parse_reports_field_errors():
    result = parse_profile_form(
        form(
            name="", okpd2="62.01\nabc", nmck_min="9 000 000", employees="много", customer_types=[]
        ),
        "x",
    )
    assert result.profile is None
    assert set(result.errors) == {"name", "okpd2", "nmck_max", "employees", "customer_types"}
    assert "abc" in result.errors["okpd2"]
    # raw input is kept to re-render the form
    assert result.values["okpd2"] == "62.01\nabc"


def test_form_round_trip_keeps_the_profile(loaded):
    profile = repo.get_profile(loaded, "webstudio")
    parsed = parse_profile_form(form(**as_form_data(profile_to_values(profile))), "webstudio")
    assert parsed.errors == {} and parsed.profile == profile


def test_preview_uses_the_match_model(loaded, now):
    profile = repo.get_profile(loaded, "webstudio")
    tenders = repo.open_tenders(loaded, now)
    result = preview(profile, tenders, now)
    verdicts = [match(t, profile, [], now).verdict.value for t in tenders]
    assert result.counts == {v: verdicts.count(v) for v in ("fit", "check", "no")}
    assert result.total == len(tenders)
    assert result.sample[0][0].number == "19187"


# --- pages ---------------------------------------------------------------------------------


def test_form_has_four_blocks(client):
    page = client.get("/profiles/new").text
    for block in ("Основная информация", "Компетенции", "Возможности", "Ограничения"):
        assert block in page


def test_new_form_prefilled_from_filters(client):
    page = client.get("/profiles/new?q=сайт&regions=77&laws=44-FZ&nmck_min=100000").text
    assert ">сайт</textarea>" in page
    assert re.search(r'value="77" checked', page)
    assert re.search(r'value="44-FZ" checked', page)
    assert 'value="100000"' in page


def test_create_profile_leads_to_platforms(client, session_factory):
    response = client.post("/profiles/new", data=VALID, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/profiles/ooo-chistyy-dvor/platforms"
    assert response.cookies.get("company") == "ooo-chistyy-dvor"
    with session_factory() as session:
        row = repo.get_profile_row(session, "ooo-chistyy-dvor")
        assert row is not None and not repo.is_rescoring(row)
        # background re-score already evaluated the tenders for the new company
        assert repo.get_score(session, "local:19187", "ooo-chistyy-dvor").verdict
    # the saved profile is shown again on the next visit
    page = client.get("/profiles/ooo-chistyy-dvor/edit").text
    assert "Веб-разработка" in page and "круглосуточно" in page


def test_create_invalid_rerenders_with_errors(client):
    response = client.post("/profiles/new", data={**VALID, "name": "", "okpd2": "xx"})
    assert response.status_code == 422
    assert "Укажите название компании" in response.text
    assert "Неверный формат кода: xx" in response.text


def test_edit_profile_rescore_only_on_change(client, session_factory):
    page = client.get("/profiles/webstudio/edit").text
    assert "WebStudio" in page and "Сохранить" in page

    with session_factory() as session:
        before = repo.get_profile_row(session, "webstudio").updated_at
        values = as_form_data(profile_to_values(repo.get_profile(session, "webstudio")))
    response = client.post("/profiles/webstudio/edit", data=values, follow_redirects=False)
    assert response.status_code == 303
    with session_factory() as session:
        assert repo.get_profile_row(session, "webstudio").updated_at == before  # unchanged

    # the company now needs a FSTEC licence: the test tender stops being ruled out
    client.post("/profiles/webstudio/edit", data={**values, "licenses": "Лицензия ФСТЭК"})
    with session_factory() as session:
        row = repo.get_profile_row(session, "webstudio")
        assert row.updated_at != before and not repo.is_rescoring(row)
        assert repo.get_score(session, "local:TEST-LIC-01", "webstudio").verdict == "fit"


def test_delete_profile(client):
    response = client.post("/profiles/it-dev/delete", follow_redirects=False)
    assert response.status_code == 303
    assert client.get("/profiles/it-dev").status_code == 404
    assert "Код и Ко" not in client.get("/").text


def test_preview_endpoint(client):
    fragment = client.post("/profiles/preview", data=VALID).text
    assert "Если сохранить профиль сейчас" in fragment and "<html" not in fragment
    assert "подойдут" in fragment and "Лучшие совпадения" in fragment
    broken = client.post("/profiles/preview", data={**VALID, "okpd2": "zz"}).text
    assert "Исправьте ошибки" in broken


def test_preview_works_before_the_name_is_filled(client):
    fragment = client.post("/profiles/preview", data={**VALID, "name": ""}).text
    assert "Если сохранить профиль сейчас" in fragment


def test_rescore_status_polling(client):
    done = client.get("/profiles/infosec/status").text
    assert "Подборка пересчитана" in done and "every 2s" not in done
    assert client.get("/profiles/nope/status").status_code == 404


def test_contract_value_and_stop_words_are_saved(client, session_factory):
    data = {
        **VALID,
        "max_contract_value": "700 000",
        "stop_words": "поставка компьютер\nобслуживание серверн",
    }
    client.post("/profiles/new", data=data)
    with session_factory() as session:
        profile = repo.get_profile(session, "ooo-chistyy-dvor")
    assert profile.max_contract_value == 700_000
    assert profile.stop_words == ["поставка компьютер", "обслуживание серверн"]
    page = client.get("/profiles/ooo-chistyy-dvor/edit").text
    assert "Крупнейший исполненный договор" in page and "Чего не берём" in page
    bad = client.post("/profiles/new", data={**VALID, "max_contract_value": "много"})
    assert bad.status_code == 422 and "Введите сумму в рублях" in bad.text
