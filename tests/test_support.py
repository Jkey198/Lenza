"""Participation support: plan, readiness, cover letter (plan screen 5)."""

from datetime import timedelta
from decimal import Decimal

import pytest

from tenders.matching import match
from tenders.models import Law, Requirement
from tenders.pipeline.documents import DocChunk
from tenders.support import DISCLAIMER, build_plan, cover_letter, readiness

from .conftest import make_tender
from .test_matching import WEBSTUDIO


def plan_for(tender, now, chunks=()):
    result = match(tender, WEBSTUDIO, list(chunks), now)
    return result, build_plan(tender, WEBSTUDIO, result, now)


def ids(items):
    return [i.id for i in items]


def test_commercial_plan(now):
    tender = make_tender(
        title="Разработка сайта",
        category="Разработка сайтов",
        law=Law.COMMERCIAL,
        platform="workspace",
        nmck=Decimal(400_000),
        price_text="до 400 000 ₽",
        requirements=[Requirement(text="Пришлите портфолио похожих проектов", source="Страница")],
        gaps=["tz_after_nda"],
    )
    _, plan = plan_for(tender, now)
    assert ids(plan.documents)[:3] == ["account", "proposal", "nda"]
    assert "PRO-аккаунтом" in plan.documents[0].hint
    portfolio = next(d for d in plan.documents if d.id == "portfolio")
    # the requirement is backed by the customer's own words
    assert portfolio.required and "портфолио" in portfolio.quote
    assert plan.steps[-2].due == tender.deadline_at
    assert plan.reminder == tender.deadline_at - timedelta(days=2)
    assert not plan.blockers


def test_state_procurement_plan_and_stop_factor(now):
    tender = make_tender(
        law=Law.FZ44,
        bid_security_percent=1.0,
        contract_security_percent=5.0,
        category="Разработка сайтов",
    )
    chunk = DocChunk("ТЗ.md", "4", "Участник должен иметь лицензию ФСТЭК России.")
    result, plan = plan_for(tender, now, [chunk])
    doc_ids = ids(plan.documents)
    for expected in ("signature", "eis-registration", "application", "price", "bid-security"):
        assert expected in doc_ids
    contract = next(d for d in plan.documents if d.id == "contract-security")
    assert not contract.required  # needed only after winning
    licence = next(d for d in plan.documents if d.id.startswith("license-"))
    assert "стоп-фактор" in licence.hint and "лицензию ФСТЭК" in licence.quote
    assert plan.blockers == result.stop_factors
    assert readiness(plan, set()).status == "blocked"


def test_open_questions_become_manual_checks(now):
    tender = make_tender(deadline_at=None, category="Разработка сайтов", law=Law.COMMERCIAL)
    _, plan = plan_for(tender, now)
    titles = [m.title for m in plan.manual_checks]
    assert "Сверить требования с оригиналом закупки" in titles
    assert "Срок подачи заявок не указан" in titles
    assert "clarify" in ids(plan.steps)
    assert plan.reminder is None
    assert plan.steps[-2].title == "Узнать срок подачи и подать заявку"


def test_readiness_counts_required_items(now):
    tender = make_tender(category="Разработка сайтов", law=Law.COMMERCIAL)
    _, plan = plan_for(tender, now)
    empty = readiness(plan, set())
    assert empty.done == 0 and empty.percent == 0 and empty.status == "in_progress"
    assert len(empty.unverified) == len(plan.manual_checks)
    everything = {i.id for i in plan.items}
    full = readiness(plan, everything)
    assert full.percent == 100 and full.status == "ready" and not full.unverified


def test_cover_letter_uses_only_known_facts(now):
    tender = make_tender(
        title="Разработка корпоративного сайта",
        category="Разработка сайтов",
        law=Law.COMMERCIAL,
        platform="workspace",
        price_text="до 400 000 ₽",
        customer="ООО «Заказчик»",
    )
    result, plan = plan_for(tender, now)
    letter = cover_letter(tender, WEBSTUDIO, result, plan)
    assert "Кому: ООО «Заказчик»" in letter
    assert "«Разработка корпоративного сайта»" in letter and "Workspace" in letter
    assert "Технологии: Python, JavaScript, React" in letter
    assert "в рамках бюджета закупки (до 400 000 ₽)" in letter
    # what the service cannot know stays a visible placeholder
    for placeholder in ("[ФИО, должность]", "[телефон, e-mail]", "срок выполнения — [укажите]"):
        assert placeholder in letter
    # dates and budget are not "why we fit"
    assert "Регион:" not in letter and "Срок подачи:" not in letter


def test_disclaimer_says_who_is_responsible():
    assert "не гарантирует" in DISCLAIMER and "уполномоченный представитель" in DISCLAIMER


@pytest.mark.parametrize("number", ["19187", "19202", "32616647581", "TEST-LIC-01"])
def test_plans_for_demo_tenders(loaded, now, number):
    from tenders.db import repo
    from tenders.matching import MatchResult

    tender = repo.get_tender(loaded, f"local:{number}")
    row = repo.get_score(loaded, tender.id, "webstudio")
    result = MatchResult.model_validate(row.details)
    profile = repo.get_profile(loaded, "webstudio")
    plan = build_plan(tender, profile, result, now)
    assert plan.documents and plan.steps and plan.manual_checks
    assert cover_letter(tender, profile, result, plan).startswith("Кому: ")
