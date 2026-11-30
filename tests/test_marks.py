"""Decisions on tenders (favorite / participate / skip) and export to eval labels."""

import pytest
from fastapi.testclient import TestClient

from tenders.db import repo
from tenders.evaluation import evaluate_labels, export_labels, load_labels
from tenders.services import run_once
from tenders.web.app import create_app

HX = {"HX-Request": "true"}
CARD = "/tenders/local:SYN-44-0001"
MARK = f"{CARD}/mark?profile=infosec"


@pytest.fixture
def client(settings, session_factory, now):
    run_once(settings, session_factory, now)
    with TestClient(create_app(settings, session_factory)) as test_client:
        yield test_client


def test_card_shows_decision_buttons(client):
    page = client.get(f"{CARD}?profile=infosec").text
    assert 'id="mark-block"' in page and "Участвуем" in page and "Не участвуем" in page


def test_mark_via_htmx_and_toggle_off(client, session_factory):
    fragment = client.post(MARK, data={"status": "participate", "note": "берём"}, headers=HX).text
    assert fragment.lstrip().startswith("{#") or 'id="mark-block"' in fragment
    assert "<html" not in fragment and "Сохранено" in fragment
    assert (
        'class="btn on" type="submit" name="status"\n                value="">Участвуем' in fragment
    )

    with session_factory() as session:
        mark = repo.get_mark(session, "local:SYN-44-0001", "infosec")
        assert (mark.status, mark.note) == ("participate", "берём")

    client.post(MARK, data={"status": "", "note": "берём"}, headers=HX)
    with session_factory() as session:
        mark = repo.get_mark(session, "local:SYN-44-0001", "infosec")
        assert mark.status is None and mark.note == "берём"


def test_mark_without_js_redirects_back(client):
    response = client.post(MARK, data={"status": "favorite"}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == f"{CARD}?profile=infosec"


def test_mark_validation(client):
    assert client.post(MARK, data={"status": "maybe"}).status_code == 422
    assert client.post(f"{CARD}/mark?profile=nope", data={"status": "skip"}).status_code == 404
    assert client.post("/tenders/x:y/mark?profile=infosec", data={}).status_code == 404


def test_marks_shown_and_filtered_in_list(client):
    client.post(MARK, data={"status": "participate"})
    client.post("/tenders/local:SYN-44-0003/mark?profile=infosec", data={"status": "skip"})
    page = client.get("/profiles/infosec", headers=HX).text
    assert "mark-participate" in page and "SYN-44-0003" not in page
    skipped = client.get("/profiles/infosec?statuses=skip", headers=HX).text
    assert "SYN-44-0003" in skipped and "Найдено: 1" in skipped


def test_export_labels_feeds_eval(client, session_factory, tmp_path):
    client.post(MARK, data={"status": "participate", "note": "наш профиль"})
    client.post("/tenders/local:SYN-44-0002/mark?profile=infosec", data={"status": "favorite"})
    client.post("/tenders/local:SYN-44-0003/mark?profile=infosec", data={"status": "skip"})
    # a note without a decision is not a label
    client.post("/tenders/local:SYN-44-0025/mark?profile=infosec", data={"note": "посмотреть"})

    out = tmp_path / "labels.csv"
    with session_factory() as session:
        assert export_labels(session, out) == 3
        labels = load_labels(out)
        report = evaluate_labels(session, labels, repo.list_profiles(session))
    assert [(lb.tender_number, lb.fit) for lb in labels] == [
        ("SYN-44-0001", True),
        ("SYN-44-0002", True),
        ("SYN-44-0003", False),
    ]
    assert labels[0].comment == "наш профиль" and labels[0].source == "local"
    assert report.total == 3 and report.accuracy == 1.0
