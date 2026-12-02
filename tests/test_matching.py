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
        ("TEST-EXP-01", "no"),  # completed contract smaller than required
    ],
)
def test_demo_tenders_for_webstudio(loaded, number, verdict):
    row = repo.get_score(loaded, f"local:{number}", "webstudio")
    assert row.verdict == verdict, row.details["verdict_reason"]


CONTRACT_REQ = (
    "Участник закупки должен подтвердить опыт исполнения одного договора "
    "на сумму не менее 1 000 000 руб."
)


def test_contract_experience_below_requirement_is_a_stop_factor(now):
    small = WEBSTUDIO.model_copy(update={"max_contract_value": Decimal(700_000)})
    result = match(site(requirements=[Requirement(text=CONTRACT_REQ)]), small, [], now)
    assert result.verdict is Verdict.NO
    assert result.stop_factors == [
        "Нет исполненного договора на сумму от 1 000 000 ₽ (крупнейший у компании — 700 000 ₽)"
    ]
    check = next(c for c in result.checks if c.requirement.startswith("Опыт: исполненный"))
    assert (check.result, check.stop) == ("mismatch", True)
    assert any(e.requirement.startswith("Исполненный договор") for e in result.evidence)


def test_contract_experience_enough_or_unknown(now):
    tender = site(requirements=[Requirement(text=CONTRACT_REQ)])
    big = WEBSTUDIO.model_copy(update={"max_contract_value": Decimal(1_200_000)})
    assert match(tender, big, [], now).verdict is Verdict.FIT
    unknown = match(tender, WEBSTUDIO, [], now)
    assert unknown.verdict is Verdict.CHECK
    assert unknown.open_questions == [
        "Подтвердить опыт: исполненный договор на сумму от 1 000 000 ₽"
    ]


def test_contract_experience_as_share_of_nmck(now):
    chunk = DocChunk(
        "Требования.md",
        "1",
        "Наличие опыта исполнения одного контракта, цена которого составляет не менее "
        "20 процентов начальной (максимальной) цены контракта.",
    )
    profile = WEBSTUDIO.model_copy(update={"max_contract_value": Decimal(50_000)})
    result = match(site(nmck=Decimal(350_000)), profile, [chunk], now)
    assert result.stop_factors == [
        "Нет исполненного договора на сумму от 70 000 ₽ (крупнейший у компании — 50 000 ₽)"
    ]


def test_contract_experience_goes_to_the_checklist(now):
    from tenders.support import build_plan

    tender = site(requirements=[Requirement(text=CONTRACT_REQ)])
    result = match(tender, WEBSTUDIO, [], now)
    plan = build_plan(tender, WEBSTUDIO, result, now)
    item = next(i for i in plan.documents if i.id == "contract-experience")
    assert "1 000 000 ₽" in item.title and item.quote == CONTRACT_REQ


def test_payment_delay_and_penalties_are_risks_with_quotes(now):
    chunks = [
        DocChunk(
            "ТЗ.md",
            "4. Порядок оплаты",
            "Оплата выполненных работ производится в течение 7 рабочих дней "
            "с даты подписания документа о приёмке.",
        ),
        DocChunk("ТЗ.md", "5. Ответственность", "За просрочку Заказчик начисляет пени."),
    ]
    plain = match(site(), WEBSTUDIO, [], now)
    result = match(site(), WEBSTUDIO, chunks, now)
    assert result.verdict is plain.verdict is Verdict.FIT  # terms inform, not decide
    assert (
        "Оплата в течение 7 раб. дн. после приёмки: до этого расходы на исполнение — "
        "за счёт компании" in result.risks
    )
    assert "В договоре есть штрафы или пени: оцените риск сорвать сроки" in result.risks
    places = {e.requirement: e.location for e in result.evidence}
    assert places["Условия оплаты"] == "раздел «4. Порядок оплаты»"
    assert places["Штрафы и неустойки"] == "раздел «5. Ответственность»"


# companies outside IT: no technologies, the kind of work is compared with services
HVAC = CompanyProfile(
    id="hvac",
    name="Климат-сервис",
    industry="Климатическое оборудование",
    services=["Монтаж кондиционеров", "Обслуживание кондиционеров", "Поставка кондиционеров"],
    nmck_min=Decimal(50_000),
    nmck_max=Decimal(2_000_000),
    min_days_to_deadline=3,
    stop_words=["чиллер"],
)
TRANSPORT = CompanyProfile(
    id="cargo",
    name="ТяжТранс",
    industry="Грузоперевозки",
    services=["Перевозка негабаритных грузов", "Перевозка спецтехники"],
    nmck_min=Decimal(100_000),
    nmck_max=Decimal(5_000_000),
    stop_words=["пассажир"],
)


def test_hvac_supply_and_installation_is_not_judged_as_software(now):
    tender = make_tender(title="Поставка и монтаж кондиционеров в административном здании")
    result = match(tender, HVAC, [], now)
    assert result.verdict is Verdict.FIT
    competence = next(c for c in result.criteria if c.key == "competence")
    assert competence.status == "ok" and "разработки" not in competence.note
    assert "Монтаж кондиционеров" in competence.note
    furniture = match(make_tender(title="Поставка офисной мебели"), HVAC, [], now)
    assert furniture.verdict is Verdict.NO


def test_transport_company_and_noise_from_adjacent_work(now):
    cargo = make_tender(title="Оказание услуг по перевозке негабаритного оборудования")
    result = match(cargo, TRANSPORT, [], now)
    assert result.verdict is Verdict.FIT
    assert not any("Технологии" in c.note for c in result.criteria)
    passengers = make_tender(title="Оказание услуг по перевозке пассажиров")
    assert match(passengers, TRANSPORT, [], now).stop_factors == ["Стоп-слово в предмете: пассажир"]


def test_service_stems_ignore_generic_words():
    from tenders.matching import service_hits

    assert service_hits(["Обслуживание кондиционеров"], "Техническое обслуживание лифтов") == []
    assert service_hits(
        ["Обслуживание кондиционеров"], "Обслуживание сплит-систем и кондиционеров"
    ) == ["Обслуживание кондиционеров"]
