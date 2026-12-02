"""Explainable match between a tender and a company (plan section 5).

A first model for the prototype, not a validated scoring method: six weighted
criteria give a 0-100 score, mandatory requirements are checked separately and
cannot be compensated by a high score, and every conclusion drawn from text points
to where that text is (platform page or document section, with a quote).
"""

import re
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field

from tenders.models import CompanyProfile, Law, Tender
from tenders.pipeline.documents import DocChunk
from tenders.pipeline.prefilter import prefilter
from tenders.text import norm, split_sentences

MODEL_VERSION = "match_v1"

CRITERIA: list[tuple[str, str, int]] = [
    ("specialization", "Соответствие специализации", 30),
    ("competence", "Технические компетенции", 25),
    ("budget", "Соответствие бюджету", 20),
    ("geography", "География выполнения", 10),
    ("terms", "Сроки", 10),
    ("experience", "Опыт и квалификация", 5),
]

FIT_SCORE = 75  # at or above, with no open questions: "Подходит"
LOW_SCORE = 50  # below: "Не подходит" even without a stop factor


class Verdict(StrEnum):
    FIT = "fit"
    CHECK = "check"
    NO = "no"


VERDICT_LABELS: dict[str, str] = {
    Verdict.FIT: "Подходит",
    Verdict.CHECK: "Проверить",
    Verdict.NO: "Не подходит",
}

# kinds of work; order matters: the first match is the tender's main category
CATEGORIES: dict[str, tuple[str, ...]] = {
    "Поставка товаров": ("поставка", "поставки товар", "книжн", "мебел"),
    "Лицензии ПО": ("неисключительных прав", "лицензий на право", "продление лицензий"),
    "Информационная безопасность": (
        "информационной безопасност",
        "информационная безопасност",
        "защиты информации",
        "защите информации",
        "фстэк",
        "скзи",
        "проникновени",
        "пентест",
    ),
    "Промышленное ПО": (
        "диспетчерск",
        "асу тп",
        "scada",
        "техническим обслуживанием и ремонт",
        "конструкторской документац",
        "телемехан",
    ),
    "Видео и мероприятия": ("видео", "мероприяти", "форум", "фотосъемк", "трансляци"),
    "Мобильные приложения": ("мобильн", "ios", "android"),
    "Веб-приложения": ("веб-сервис", "веб-приложен", "pwa", "кабинет", "геосервис", "платформ"),
    "CRM и автоматизация": (
        "crm",
        "erp",
        "1с",
        "документооборот",
        "автоматизац",
        "учета",
        "отчетн",
    ),
    "Разработка сайтов": (
        "сайт",
        "лендинг",
        "верстк",
        "wordpress",
        "joomla",
        "битрикс",
        "tilda",
        "интернет-магазин",
        "веб-разработк",
    ),
    "Дизайн и маркетинг": ("дизайн", "seo", "контекст", "smm", "маркетинг"),
    "Разработка ПО": (
        "программного обеспечения",
        "программное обеспечение",
        "информационной системы",
        "информационная система",
        "информационных систем",
        "разработка по",
        "сопровождение по",
    ),
}
# fallback when nothing more specific is named: "разработка" alone means software work
GENERIC_DEVELOPMENT = "разработк"
# adjacent kinds of work count as a partial match
RELATED: dict[str, set[str]] = {
    "Разработка ПО": {"Веб-приложения", "CRM и автоматизация", "Мобильные приложения"},
    "CRM и автоматизация": {"Разработка ПО", "Веб-приложения"},
    "Веб-приложения": {"Разработка сайтов", "Разработка ПО", "CRM и автоматизация"},
    "Разработка сайтов": {"Веб-приложения", "Дизайн и маркетинг"},
    "Мобильные приложения": {"Веб-приложения", "Разработка ПО"},
    "Дизайн и маркетинг": {"Разработка сайтов"},
}
# work that is not development at all: technical competences do not apply
NON_DEVELOPMENT = {"Поставка товаров", "Лицензии ПО"}

# technology -> patterns in normalized text
TECHNOLOGIES: dict[str, str] = {
    "Python": r"python|django|fastapi|flask",
    "JavaScript": r"javascript|typescript|node\.?js",
    "React": r"react",
    "Vue": r"\bvue",
    "PHP": r"\bphp|laravel",
    "WordPress": r"wordpress",
    "Joomla": r"joomla",
    "1С": r"\b1с\b|\b1c\b",
    "Битрикс": r"битрикс|bitrix",
    "Java": r"\bjava\b",
    ".NET": r"\.net\b|c#",
    "Flutter": r"flutter",
    "Swift": r"\bswift\b",
    "Kotlin": r"kotlin",
}
# requirements a profile technology covers without being named literally
IMPLIED_BY: dict[str, set[str]] = {
    "PWA": {"JavaScript", "React", "Vue"},
    "Картографический API": {"JavaScript", "React", "Vue"},
}
EXTRA_REQUIREMENTS: dict[str, str] = {
    "PWA": r"\bpwa\b",
    "Картографический API": r"яндекс карт|google maps",
}
FLEXIBLE_STACK = re.compile(r"стек[^.]{0,40}(обсудить|на выбор|не определ)")

# mandatory permits: (pattern, label, tokens in the profile that cover it)
LICENSES: list[tuple[re.Pattern[str], str, tuple[str, ...]]] = [
    (re.compile(r"лицензи\w*\s+фстэк"), "Лицензия ФСТЭК", ("фстэк",)),
    (re.compile(r"лицензи\w*\s+фсб"), "Лицензия ФСБ", ("фсб",)),
    (re.compile(r"государственн\w* тайн"), "Допуск к гостайне", ("гостайн",)),
    (re.compile(r"членств\w* в сро|член\w* сро"), "Членство в СРО", ("сро",)),
    (re.compile(r"лицензи\w* на медицинск"), "Медицинская лицензия", ("медицинск",)),
]
EXPERIENCE_YEARS = re.compile(r"опыт[^.]{0,90}?не менее (\d+)\s*(лет|года|год)")
PORTFOLIO = re.compile(
    r"портфолио|реализованные проекты|примера? подобн|ссылки на работ|примеры работ"
)
NO_ADVANCE = re.compile(r"аванс\w* не предусмотр|без аванс")
# "опыт исполнения договора ... на сумму не менее 1 000 000 руб." (sentence-level search)
CONTRACT_SUM = re.compile(
    r"опыт\w*.{0,250}?(?:договор|контракт).{0,200}?не менее\s*(\d[\d\s]*(?:[.,]\d+)?)"
    r"\s*(млн|тыс|руб|₽)"
)
# "... цена которого составляет не менее 20 процентов начальной (максимальной) цены"
CONTRACT_PCT = re.compile(
    r"опыт\w*.{0,250}?(?:договор|контракт).{0,200}?не менее\s*(\d+(?:[.,]\d+)?)\s*"
    r"(?:%|процент).{0,60}?(?:нмц|начальн)"
)
MULTIPLIERS = {"млн": Decimal(1_000_000), "тыс": Decimal(1_000)}
# payment after delivery: the company finances the work until then (transport, HVAC interviews)
PAYMENT_DELAY = re.compile(
    r"оплат\w*.{0,120}?в течение (\d+)\s*(рабочих|календарных)?\s*(?:дн|день|дня)"
)
PENALTY = re.compile(r"неустойк|штраф|\bпени\b|\bпеня\b")

BLOCKING_GAPS = {
    "budget_conflict": "Бюджет на странице противоречив",
    "requirements_not_loaded": (
        "Требования к участникам — во вложенных документах, они не загружены"
    ),
}
MILD_GAPS = {"tz_after_nda": "Подробное ТЗ заказчик даёт только после NDA"}


class Criterion(BaseModel):
    key: str
    label: str
    weight: int
    points: float
    status: Literal["ok", "partial", "fail", "unknown"]
    note: str


class Check(BaseModel):
    """One row of "требование закупки / профиль компании / результат"."""

    requirement: str
    profile: str
    result: Literal["match", "mismatch", "unknown"]
    stop: bool = False


class Evidence(BaseModel):
    requirement: str
    document: str
    location: str
    quote: str
    url: str | None = None


class MatchResult(BaseModel):
    version: str = MODEL_VERSION
    score: int
    verdict: Verdict
    verdict_reason: str
    category: str
    criteria: list[Criterion]
    checks: list[Check]
    reasons: list[str]
    risks: list[str]
    stop_factors: list[str]
    open_questions: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)


def money(value: Decimal | float | int | None) -> str:
    return "не указан" if value is None else f"{float(value):,.0f}".replace(',', ' ') + " ₽"


def detect_categories(text: str) -> list[str]:
    text = f" {norm(text)} "
    found = [name for name, patterns in CATEGORIES.items() if any(p in text for p in patterns)]
    if not found and GENERIC_DEVELOPMENT in text:
        found.append("Разработка ПО")
    return found


def profile_categories(profile: CompanyProfile) -> set[str]:
    text = " ".join([profile.niche, profile.description, *profile.services, *profile.keywords])
    return set(detect_categories(text))


def detect_technologies(text: str) -> set[str]:
    text = norm(text)
    found = {name for name, pattern in TECHNOLOGIES.items() if re.search(pattern, text)}
    found |= {name for name, pattern in EXTRA_REQUIREMENTS.items() if re.search(pattern, text)}
    return found


# words that say nothing about the kind of work: "оказание услуг по обслуживанию ..."
GENERIC_STEMS = {"услуг", "работ", "оказан", "выполнен", "обслуживан", "поставк", "закупк"}
WORD = re.compile(r"[a-zа-я0-9]+")


def _stems(phrase: str) -> list[str]:
    """Crude Russian stems: drop a two-letter ending, keep at least four letters."""
    stems = []
    for word in WORD.findall(norm(phrase)):
        if len(word) < 4:
            continue
        stem = word[: max(4, len(word) - 2)]
        if not any(stem.startswith(g) or g.startswith(stem) for g in GENERIC_STEMS):
            stems.append(stem)
    return stems


def service_hits(services: list[str], text: str) -> list[str]:
    """Company services named in the tender text: at least half of a service's stems.

    Used for companies outside IT (no technologies in the profile): the category and
    technology dictionaries above describe software work only.
    """
    text = norm(text)
    hits = []
    for service in services:
        stems = _stems(service)
        if stems and 2 * sum(stem in text for stem in stems) >= len(stems):
            hits.append(service)
    return hits


class _Sources:
    """Search tender requirements and document chunks, remembering where text was found."""

    def __init__(self, tender: Tender, chunks: list[DocChunk]) -> None:
        self.tender = tender
        self.chunks = chunks
        self.texts: list[tuple[str, str, str, str | None]] = []  # text, document, location, url
        for req in tender.requirements:
            self.texts.append(
                (req.text, req.source or "Страница закупки", "требования", tender.url)
            )
        for chunk in chunks:
            for sentence in split_sentences(chunk.text):
                self.texts.append((sentence, chunk.file, f"раздел «{chunk.section}»", None))
        self.all_text = norm(
            " ".join([tender.title, tender.description, *[t[0] for t in self.texts]])
        )

    def find(self, pattern: re.Pattern[str], requirement: str) -> Evidence | None:
        for text, document, location, url in self.texts:
            if pattern.search(norm(text)):
                return Evidence(
                    requirement=requirement,
                    document=document,
                    location=location,
                    quote=text,
                    url=url,
                )
        return None


def _years(value: float) -> str:
    n = int(value) if float(value).is_integer() else value
    if isinstance(n, float):
        return f"{n:g} года"
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} год"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} года"
    return f"{n} лет"


def _years_after_min(value: int) -> str:
    """Genitive after "не менее": 1 года, 2 лет, 5 лет."""
    return f"{value} года" if value % 10 == 1 and value % 100 != 11 else f"{value} лет"


def _days_label(days: float) -> str:
    return f"{max(days, 0):.0f} дн."


def _required_contract(src: _Sources, tender: Tender) -> tuple[Decimal, Evidence] | None:
    """Minimal value of one completed similar contract the customer requires, if stated."""
    hit = src.find(CONTRACT_SUM, "Исполненный договор")
    if hit:
        found = CONTRACT_SUM.search(norm(hit.quote))
        amount = Decimal(re.sub(r"\s", "", found.group(1)).replace(",", "."))
        return amount * MULTIPLIERS.get(found.group(2), Decimal(1)), hit
    hit = src.find(CONTRACT_PCT, "Исполненный договор")
    if hit and tender.nmck:
        found = CONTRACT_PCT.search(norm(hit.quote))
        share = Decimal(found.group(1).replace(",", ".")) / 100
        return (tender.nmck * share).quantize(Decimal(1)), hit
    return None


def match(
    tender: Tender, profile: CompanyProfile, chunks: list[DocChunk], now: datetime
) -> MatchResult:
    src = _Sources(tender, chunks)
    criteria: list[Criterion] = []
    checks: list[Check] = []
    reasons: list[str] = []
    risks: list[str] = []
    stops: list[str] = []
    questions: list[str] = []
    evidence: list[Evidence] = []
    weights = {key: (label, weight) for key, label, weight in CRITERIA}

    def add(key: str, ratio: float, status: str, note: str) -> None:
        label, weight = weights[key]
        criteria.append(
            Criterion(
                key=key,
                label=label,
                weight=weight,
                points=round(weight * ratio, 1),
                status=status,
                note=note,
            )
        )

    # 1. specialization -------------------------------------------------------------
    tender_cats = ([tender.category] if tender.category else []) + [
        c for c in detect_categories(f"{tender.title} {tender.description}") if c != tender.category
    ]
    category = tender_cats[0] if tender_cats else ""
    own = profile_categories(profile)
    pre = prefilter(tender, profile, now)
    keyword_ratio = 0.0
    if pre.matched_keywords or pre.matched_okpd2:
        keyword_ratio = 1.0 if (pre.matched_keywords and pre.matched_okpd2) else 0.8
    services = ", ".join(profile.services) or profile.niche or "не указана"

    # companies outside IT describe themselves by services, not by a software stack
    by_services = bool(profile.services) and not profile.technologies
    own_hits = (
        service_hits(profile.services, f"{tender.title} {tender.description}")
        if by_services
        else []
    )
    if by_services and not keyword_ratio:
        if own_hits:
            ratio, status = 1.0, "ok"
            note = f"Совпадает с услугами компании: {', '.join(own_hits)}"
        else:
            ratio, status = 0.0, "fail"
            note = "Вид работ не похож на услуги компании"
    elif category and own:
        if category in own:
            ratio, status, note = 1.0, "ok", f"Совпадает со специализацией: {category.lower()}"
        elif own & RELATED.get(category, set()):
            ratio, status, note = 0.6, "partial", f"Смежная задача: {category.lower()}"
        else:
            ratio, status, note = (
                0.0,
                "fail",
                f"Не совпадает со специализацией: закупка — {category.lower()}",
            )
        if 0 < ratio < keyword_ratio:
            ratio, status = keyword_ratio, "ok"
            note += "; совпали ключевые слова профиля"
    elif keyword_ratio:
        ratio, status = keyword_ratio, "ok"
        hits = pre.matched_keywords or pre.matched_okpd2
        note = f"Совпали ключевые слова или ОКПД2 профиля: {', '.join(hits)}"
    elif category:
        ratio, status, note = (
            0.0,
            "fail",
            f"Закупка — {category.lower()}, в профиле такой специализации нет",
        )
    elif own or profile.keywords or profile.okpd2:
        # the company described its work and this tender is like none of it
        ratio, status, note = 0.0, "fail", "Вид работ не похож на специализацию компании"
    else:
        ratio, status, note = 0.5, "unknown", "Специализацию сравнить не с чем: заполните услуги"
        questions.append("Заполните услуги компании в профиле")
    add("specialization", ratio, status, note)
    checks.append(
        Check(
            requirement=f"Вид работ: {category or 'не определён'}",
            profile=services,
            result={"ok": "match", "fail": "mismatch"}.get(status, "unknown"),
        )
    )
    if status in ("ok", "partial"):
        reasons.append(note)
    elif status == "fail":
        risks.append(note)

    hit_stop = [w for w in profile.stop_words if norm(w) in norm(tender.title)]
    if hit_stop:
        stops.append(f"Стоп-слово в предмете: {', '.join(hit_stop)}")
        checks.append(
            Check(
                requirement=f"Предмет содержит «{hit_stop[0]}»",
                profile="Компания исключает такие закупки",
                result="mismatch",
                stop=True,
            )
        )

    # 2. technical competences ----------------------------------------------------------
    own_tech = detect_technologies(" ".join(profile.technologies + profile.capabilities))
    own_tech |= {t for t in profile.technologies}
    needed = detect_technologies(src.all_text)
    off_profile = status == "fail"
    if by_services:
        if own_hits:
            add("competence", 1.0, "ok", f"Работы совпадают с услугами: {', '.join(own_hits)}")
        elif off_profile:
            add("competence", 0.0, "fail", "Работы закупки не совпадают с услугами компании")
        else:
            add("competence", 0.7, "unknown", "Уточните, входят ли работы закупки в ваши услуги")
    elif category in NON_DEVELOPMENT:
        add("competence", 0.0, "fail", "Закупка товаров или лицензий, а не разработки")
    elif off_profile and not needed:
        add("competence", 0.0, "fail", "Вид работ не связан с компетенциями компании")
    elif not needed:
        if FLEXIBLE_STACK.search(src.all_text):
            add("competence", 0.8, "partial", "Стек заказчик готов обсудить с исполнителем")
        else:
            add("competence", 0.7, "unknown", "Технологии в закупке не указаны — уточнить")
    else:
        covered = {t for t in needed if t in own_tech or IMPLIED_BY.get(t, set()) & own_tech}
        missing = sorted(needed - covered)
        ratio = len(covered) / len(needed)
        if not missing:
            add("competence", 1.0, "ok", f"Нужны {', '.join(sorted(needed))} — есть у компании")
            reasons.append(f"Технологии закупки есть у компании: {', '.join(sorted(needed))}")
        else:
            add(
                "competence",
                ratio,
                "partial" if covered else "fail",
                f"Нужны {', '.join(missing)} — в профиле нет",
            )
            risks.append(f"Нужны технологии, которых нет в профиле: {', '.join(missing)}")
            questions.append(f"Есть ли компетенции: {', '.join(missing)}")
        checks.append(
            Check(
                requirement=f"Технологии: {', '.join(sorted(needed))}",
                profile=", ".join(profile.technologies) or "не указаны",
                result="match" if not missing else "mismatch",
            )
        )

    # 3. budget ---------------------------------------------------------------------------
    price_max = tender.nmck if tender.nmck else None
    price_min = tender.price_min or price_max
    price_label = tender.price_text or money(price_max)
    range_label = f"{money(profile.nmck_min)} – {money(profile.nmck_max)}"
    if "budget_conflict" in tender.gaps:
        add("budget", 0.5, "unknown", f"{BLOCKING_GAPS['budget_conflict']}: уточнить у заказчика")
        questions.append(BLOCKING_GAPS["budget_conflict"])
        budget_result = "unknown"
    elif price_max is None:
        add("budget", 0.5, "unknown", "Бюджет не указан")
        questions.append("Бюджет не указан")
        budget_result = "unknown"
    elif profile.nmck_max is not None and price_min > profile.nmck_max:
        add(
            "budget",
            0.0,
            "fail",
            f"{price_label} выше максимума компании ({money(profile.nmck_max)})",
        )
        risks.append(f"Финансовое ограничение: бюджет {price_label} выше возможностей компании")
        questions.append("Хватит ли ресурсов на проект такого объёма")
        budget_result = "mismatch"
    elif profile.nmck_max is not None and price_max > profile.nmck_max:
        add("budget", 0.6, "partial", f"Верхняя граница {price_label} выше максимума компании")
        budget_result = "unknown"
    elif profile.nmck_min is not None and price_max < profile.nmck_min:
        add("budget", 0.4, "partial", f"{price_label} ниже минимального бюджета компании")
        risks.append(f"Бюджет {price_label} ниже минимального порога компании")
        questions.append("Окупится ли проект при таком бюджете")
        budget_result = "mismatch"
    else:
        add("budget", 1.0, "ok", f"{price_label} — в диапазоне компании")
        reasons.append("Бюджет входит в диапазон компании")
        budget_result = "match"
    checks.append(
        Check(requirement=f"Бюджет: {price_label}", profile=range_label, result=budget_result)
    )

    # 4. geography ------------------------------------------------------------------------
    region = tender.region_name or "не указан"
    if tender.remote:
        add("geography", 1.0, "ok", "Работу можно выполнять удалённо")
        geo_result = "match"
    elif not profile.regions:
        add("geography", 1.0, "ok", f"Регион {region}: компания работает по всей России")
        geo_result = "match"
    elif tender.region_code in profile.regions:
        add("geography", 1.0, "ok", f"Регион {region} входит в географию компании")
        geo_result = "match"
    elif tender.region_code is None:
        add("geography", 0.5, "unknown", "Регион выполнения не указан")
        geo_result = "unknown"
    elif profile.remote_ok and tender.remote is None:
        add("geography", 0.5, "partial", f"Регион {region}: уточнить, возможна ли удалённая работа")
        questions.append(f"Можно ли работать удалённо (регион {region})")
        geo_result = "unknown"
    else:
        add("geography", 0.0, "fail", f"Регион {region} вне географии компании")
        risks.append(f"Регион {region} вне географии компании")
        geo_result = "mismatch"
    checks.append(
        Check(
            requirement=f"Регион: {region}" + (" (удалённо)" if tender.remote else ""),
            profile="Вся Россия"
            if not profile.regions
            else ", ".join(profile.regions) + (", удалённо" if profile.remote_ok else ""),
            result=geo_result,
        )
    )

    # 5. terms ------------------------------------------------------------------------------
    days = tender.days_to_deadline(now)
    need = profile.min_days_to_deadline
    if days is None:
        add("terms", 0.5, "unknown", "Срок подачи заявок не указан")
        questions.append("Срок подачи заявок не указан")
        terms_result = "unknown"
        deadline_label = "не указан"
    else:
        deadline_label = f"{tender.deadline_at:%d.%m.%Y} ({_days_label(days)})"
        if days < need:
            add(
                "terms",
                0.2,
                "fail",
                f"До окончания подачи {_days_label(days)}, компании нужно не меньше {need}",
            )
            risks.append(f"Мало времени на заявку: {_days_label(days)}")
            questions.append("Успеете ли подготовить заявку")
            terms_result = "mismatch"
        else:
            add("terms", 1.0, "ok", f"До окончания подачи {_days_label(days)}")
            terms_result = "match"
    checks.append(
        Check(
            requirement=f"Срок подачи: {deadline_label}",
            profile=f"Нужно не меньше {need} дн." if need else "Без ограничения",
            result=terms_result,
        )
    )

    # 6. experience -----------------------------------------------------------------------
    years_hit = src.find(EXPERIENCE_YEARS, "Опыт работы")
    portfolio_hit = src.find(PORTFOLIO, "Портфолио")
    have = profile.experience_years
    exp_ratio, exp_status, exp_notes = 1.0, "ok", []
    if years_hit:
        required = int(EXPERIENCE_YEARS.search(norm(years_hit.quote)).group(1))
        years_hit.requirement = f"Опыт не менее {_years_after_min(required)}"
        evidence.append(years_hit)
        if have is None:
            exp_ratio, exp_status = 0.5, "unknown"
            exp_notes.append(
                f"Нужен опыт не менее {_years_after_min(required)} — в профиле не указан"
            )
            questions.append("Подтвердить опыт работы")
        elif have >= required:
            exp_notes.append(
                f"Нужен опыт не менее {_years_after_min(required)} — у компании {_years(have)}"
            )
        else:
            exp_ratio, exp_status = 0.0, "fail"
            exp_notes.append(
                f"Нужен опыт не менее {_years_after_min(required)} — у компании {_years(have)}"
            )
            risks.append(
                f"Требуется опыт не менее {_years_after_min(required)}, у компании {_years(have)}"
            )
        checks.append(
            Check(
                requirement=f"Опыт не менее {_years_after_min(required)}",
                profile="не указан" if have is None else _years(have),
                result="unknown" if have is None else ("match" if have >= required else "mismatch"),
            )
        )
    contract = _required_contract(src, tender)
    if contract:
        required_sum, hit = contract
        hit.requirement = f"Исполненный договор на сумму от {money(required_sum)}"
        evidence.append(hit)
        largest = profile.max_contract_value
        if largest is None:
            exp_ratio, exp_status = min(exp_ratio, 0.5), "unknown"
            exp_notes.append(
                f"Нужен исполненный договор на сумму от {money(required_sum)} — в профиле не указан"
            )
            questions.append(
                f"Подтвердить опыт: исполненный договор на сумму от {money(required_sum)}"
            )
        elif largest >= required_sum:
            exp_notes.append(
                f"Нужен договор на сумму от {money(required_sum)} — у компании {money(largest)}"
            )
            reasons.append(f"Опыт по сумме договора подтверждается: {money(largest)}")
        else:
            exp_ratio, exp_status = 0.0, "fail"
            exp_notes.append(
                f"Нужен договор на сумму от {money(required_sum)} — у компании {money(largest)}"
            )
            stops.append(
                f"Нет исполненного договора на сумму от {money(required_sum)} "
                f"(крупнейший у компании — {money(largest)})"
            )
        checks.append(
            Check(
                requirement=f"Опыт: исполненный договор на сумму от {money(required_sum)}",
                profile="не указан" if largest is None else f"крупнейший — {money(largest)}",
                result="unknown"
                if largest is None
                else ("match" if largest >= required_sum else "mismatch"),
                stop=largest is not None and largest < required_sum,
            )
        )
    if portfolio_hit:
        evidence.append(portfolio_hit)
        if profile.portfolio:
            exp_notes.append("Нужно портфолио — у компании есть")
        else:
            exp_ratio, exp_status = min(exp_ratio, 0.5), "partial"
            exp_notes.append("Нужно портфолио — в профиле не указано")
            questions.append("Подобрать портфолио под требования заказчика")
        checks.append(
            Check(
                requirement="Портфолио / примеры похожих проектов",
                profile=profile.portfolio or "не указано",
                result="match" if profile.portfolio else "unknown",
            )
        )
    add(
        "experience",
        exp_ratio,
        exp_status,
        "; ".join(exp_notes) or "Особых требований к опыту не найдено",
    )

    # mandatory requirements: cannot be compensated by the score ------------------------
    covered_text = norm(" ".join(profile.licenses + profile.capabilities))
    for pattern, label, tokens in LICENSES:
        hit = src.find(pattern, label)
        if not hit:
            continue
        evidence.append(hit)
        has = any(token in covered_text for token in tokens)
        checks.append(
            Check(
                requirement=label,
                profile="Есть" if has else "Нет",
                result="match" if has else "mismatch",
                stop=not has,
            )
        )
        if has:
            reasons.append(f"{label} — есть у компании")
        else:
            stops.append(f"Требуется {label[0].lower()}{label[1:]}, у компании её нет")

    limits = profile.constraints
    for value, limit, label in (
        (tender.bid_security_percent, limits.max_bid_security_percent, "Обеспечение заявки"),
        (
            tender.contract_security_percent,
            limits.max_contract_security_percent,
            "Обеспечение контракта",
        ),
    ):
        if value is None or limit is None:
            continue
        ok = value <= limit
        checks.append(
            Check(
                requirement=f"{label}: {value:g}%",
                profile=f"не больше {limit:g}%",
                result="match" if ok else "mismatch",
                stop=not ok,
            )
        )
        if not ok:
            stops.append(f"{label} {value:g}% больше допустимых {limit:g}%")

    is_gov = tender.law in (Law.FZ44, Law.FZ223)
    wanted = "gov" if is_gov else "commercial"
    if profile.customer_types and wanted not in profile.customer_types:
        kind = "госзаказчик" if is_gov else "коммерческий заказчик"
        stops.append(f"Компания не работает с типом заказчика: {kind}")
        checks.append(
            Check(
                requirement=f"Заказчик: {kind}", profile="Не работаем", result="mismatch", stop=True
            )
        )

    if profile.requires_advance:
        hit = src.find(NO_ADVANCE, "Аванс")
        if hit:
            evidence.append(hit)
            stops.append("Аванс не предусмотрен, а компания работает только с авансом")
            checks.append(
                Check(
                    requirement="Аванс не предусмотрен",
                    profile="Только с авансом",
                    result="mismatch",
                    stop=True,
                )
            )

    for phrase in profile.unacceptable_conditions:
        hit = src.find(re.compile(re.escape(norm(phrase))), f"Неприемлемое условие: {phrase}")
        if hit:
            evidence.append(hit)
            stops.append(f"Неприемлемое условие: {phrase}")
            checks.append(
                Check(
                    requirement=hit.quote[:120],
                    profile=f"Неприемлемо: {phrase}",
                    result="mismatch",
                    stop=True,
                )
            )

    # contract terms worth weighing; they inform, but do not change the verdict
    terms_risks: list[str] = []
    payment = src.find(PAYMENT_DELAY, "Условия оплаты")
    if payment:
        found = PAYMENT_DELAY.search(norm(payment.quote))
        kind = {"рабочих": " раб.", "календарных": " календ."}.get(found.group(2) or "", "")
        after = " после приёмки" if re.search(r"прием|акт", norm(payment.quote)) else ""
        evidence.append(payment)
        terms_risks.append(
            f"Оплата в течение {found.group(1)}{kind} дн.{after}: до этого расходы "
            "на исполнение — за счёт компании"
        )
    penalty = src.find(PENALTY, "Штрафы и неустойки")
    if penalty:
        evidence.append(penalty)
        terms_risks.append("В договоре есть штрафы или пени: оцените риск сорвать сроки")

    for gap in tender.gaps:
        if gap in BLOCKING_GAPS and BLOCKING_GAPS[gap] not in questions:
            questions.append(BLOCKING_GAPS[gap])
        elif gap in MILD_GAPS:
            risks.append(MILD_GAPS[gap])

    # verdict ---------------------------------------------------------------------------
    score = round(sum(c.points for c in criteria))
    blocking = questions
    if stops:
        verdict, why = Verdict.NO, f"Стоп-фактор: {stops[0]}"
    elif score < LOW_SCORE:
        verdict, why = Verdict.NO, "Низкое соответствие профилю компании"
    elif blocking or score < FIT_SCORE:
        verdict = Verdict.CHECK
        why = (risks or blocking or ["Соответствие среднее: проверьте риски"])[0]
    else:
        verdict, why = Verdict.FIT, "Высокое соответствие, обязательные требования выполнены"

    return MatchResult(
        score=score,
        verdict=verdict,
        verdict_reason=why,
        category=category,
        criteria=criteria,
        checks=checks,
        reasons=reasons[:4] or ["Явных совпадений с профилем немного"],
        risks=list(dict.fromkeys(stops + risks + terms_risks)),
        stop_factors=stops,
        open_questions=list(dict.fromkeys(questions)),
        evidence=evidence,
    )
