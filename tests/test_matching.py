"""Explainable match model (plan section 5) on unit cases and on the real demo tenders."""

from decimal import Decimal

import pytest

from tenders.db import repo
from tenders.matching import CRITERIA, Verdict, match
from tenders.models import CompanyProfile, Constraints, Law, Requirement
from tenders.pipeline.documents import DocChunk

from .conftest import make_tender

WEBSTUDIO = CompanyProfile(
    id="ws",
    name="WebStudio",
    industry="IT",
    niche="Веб-разработка",
    services=["Сайты", "CRM", "Веб-приложения"],
    technologies=["Python", "JavaScript", "React"],
    experience_years=3,
    portfolio="15 сайтов",
    nmck_min=Decimal(100_000),
    nmck_max=Decimal(1_500_000),
    min_days_to_deadline=3,
    constraints=Constraints(max_bid_security_percent=30, max_contract_security_percent=30),
)


def site(**overrides):
    data = dict(
        title="Разработка корпоративного сайта",
        category="Разработка сайтов",
        law=Law.COMMERCIAL,
        nmck=Decimal(350_000),
        okpd2=[],
    )
    data.update(overrides)
    return make_tender(**data)


def test_weights_add_up_to_100():
    assert sum(weight for _, _, weight in CRITERIA) == 100


def test_good_site_fits_with_explanation(now):
    result = match(site(), WEBSTUDIO, [], now)
    assert result.verdict is Verdict.FIT
    assert [c.key for c in result.criteria] == [key for key, _, _ in CRITERIA]
    assert result.score == round(sum(c.points for c in result.criteria))
    assert "Бюджет входит в диапазон компании" in result.reasons


def test_licence_is_a_stop_factor_regardless_of_score(now):
    chunk = DocChunk("ТЗ.md", "4. Требования", "Участник должен иметь лицензию ФСТЭК России.")
    result = match(site(), WEBSTUDIO, [chunk], now)
    assert result.score >= 80  # the rest of the tender fits perfectly
    assert result.verdict is Verdict.NO
    assert result.stop_factors == ["Требуется лицензия ФСТЭК, у компании её нет"]
    licence = next(c for c in result.checks if c.requirement == "Лицензия ФСТЭК")
    assert (licence.profile, licence.result, licence.stop) == ("Нет", "mismatch", True)
    # the conclusion points to the exact place in the document
    evidence = result.evidence[0]
    assert (evidence.document, evidence.location) == ("ТЗ.md", "раздел «4. Требования»")
    assert "лицензию ФСТЭК" in evidence.quote


def test_licence_present_is_a_reason(now):
    licensed = WEBSTUDIO.model_copy(update={"licenses": ["Лицензия ФСТЭК на ТЗКИ"]})
    chunk = DocChunk("ТЗ.md", "4", "Нужна лицензия ФСТЭК.")
    result = match(site(), licensed, [chunk], now)
    assert result.verdict is Verdict.FIT and not result.stop_factors


def test_budget_above_company_is_a_financial_limit(now):
    result = match(site(nmck=Decimal(3_000_000)), WEBSTUDIO, [], now)
    budget = next(c for c in result.criteria if c.key == "budget")
    assert budget.points == 0 and budget.status == "fail"
    assert result.verdict is Verdict.CHECK
    assert result.risks[0].startswith("Финансовое ограничение")


def test_unknown_data_means_check(now):
    no_deadline = match(site(deadline_at=None), WEBSTUDIO, [], now)
    assert no_deadline.verdict is Verdict.CHECK
    assert "Срок подачи заявок не указан" in no_deadline.open_questions
    conflict = match(site(gaps=["budget_conflict"]), WEBSTUDIO, [], now)
    assert conflict.verdict is Verdict.CHECK


def test_other_specialization_is_low_match(now):
    supply = make_tender(title="Поставка офисной мебели", law=Law.FZ44, okpd2=["31.01"])
    result = match(supply, WEBSTUDIO, [], now)
    assert result.verdict is Verdict.NO and result.verdict_reason.startswith("Низкое")
    assert next(c for c in result.criteria if c.key == "competence").points == 0


def test_missing_technologies_and_portfolio(now):
    tender = site(
        requirements=[
            Requirement(text="Нужно перенести сайт с Joomla на WordPress"),
            Requirement(text="Пришлите портфолио"),
        ]
    )
    result = match(tender, WEBSTUDIO.model_copy(update={"portfolio": ""}), [], now)
    competence = next(c for c in result.criteria if c.key == "competence")
    assert competence.status == "fail" and "WordPress" in competence.note
    assert "Подобрать портфолио под требования заказчика" in result.open_questions


def test_security_and_customer_type_limits(now):
    strict = WEBSTUDIO.model_copy(
        update={
            "customer_types": ["commercial"],
            "constraints": Constraints(max_contract_security_percent=10),
        }
    )
    result = match(site(law=Law.FZ44, contract_security_percent=30.0), strict, [], now)
    assert result.verdict is Verdict.NO
    assert len(result.stop_factors) == 2


@pytest.mark.parametrize(
    ("number", "verdict"),
    [
        ("19187", "fit"),  # web application
        ("19202", "fit"),  # CRM
        ("19198", "check"),  # site, but applications close tomorrow
        ("19177", "check"),  # conflicting budget, WordPress not in profile
        ("32616647581", "check"),  # budget above the company's maximum
        ("32616648858", "check"),  # no application deadline stated
        ("32616647671", "no"),  # industrial software
        ("0372200073126000070", "no"),  # supply of goods
        ("TEST-LIC-01", "no"),  # licence stop factor
    ],
)
def test_demo_tenders_for_webstudio(loaded, number, verdict):
    row = repo.get_score(loaded, f"local:{number}", "webstudio")
    assert row.verdict == verdict, row.details["verdict_reason"]
