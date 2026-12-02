"""Catalogue of tender platforms and rules that recommend them to a company (plan section 3).

The catalogue is information and links only: the MVP does not integrate with the
platforms' APIs. Descriptions should be re-checked against the platforms' own sites
before the defence. Logos are replaced by letter badges: no third-party trademarks.
"""

from dataclasses import dataclass, field
from decimal import Decimal

from tenders.matching import profile_categories
from tenders.models import CompanyProfile


@dataclass(frozen=True)
class Platform:
    id: str
    name: str
    badge: str  # letters shown instead of a logo
    color: str
    kind: str
    specialization: str
    description: str
    url: str


PLATFORMS: dict[str, Platform] = {
    p.id: p
    for p in [
        Platform(
            id="eis",
            name="ЕИС",
            badge="ЕИС",
            color="#1f4e9c",
            kind="Государственная",
            specialization="Государственные закупки 44-ФЗ и 223-ФЗ",
            description="Единая информационная система в сфере закупок: здесь публикуются "
            "извещения госзаказчиков и госкомпаний. Сами торги проходят на электронных площадках.",
            url="https://zakupki.gov.ru/",
        ),
        Platform(
            id="b2b-center",
            name="B2B-Center",
            badge="B2B",
            color="#0b7a75",
            kind="Коммерческая",
            specialization="Различные отрасли, в том числе разработка ПО",
            description="Электронная торговая площадка для коммерческих закупок и закупок по "
            "223-ФЗ; в поиске собраны и закупки из ЕИС, с рубриками по отраслям.",
            url="https://www.b2b-center.ru/",
        ),
        Platform(
            id="workspace",
            name="Workspace",
            badge="WS",
            color="#7c3aed",
            kind="Специализированная",
            specialization="Digital: сайты, сервисы, CRM, маркетинг",
            description="Тендерная площадка digital-проектов: бизнес публикует задачи на "
            "разработку сайтов, веб-сервисов, CRM и продвижение. Отклики — с платным аккаунтом.",
            url="https://workspace.ru/tenders/",
        ),
        Platform(
            id="rts-tender",
            name="РТС-тендер",
            badge="РТС",
            color="#c2410c",
            kind="Универсальная",
            specialization="Различные отрасли",
            description="Федеральная электронная площадка: торги по 44-ФЗ и 223-ФЗ, "
            "коммерческие закупки и закупки малого объёма.",
            url="https://www.rts-tender.ru/",
        ),
        Platform(
            id="fabrikant",
            name="Фабрикант",
            badge="Ф",
            color="#b45309",
            kind="Универсальная",
            specialization="Различные отрасли",
            description="Электронная торговая площадка для коммерческих закупок и закупок "
            "по 223-ФЗ.",
            url="https://www.fabrikant.ru/",
        ),
        Platform(
            id="zakupki-mos",
            name="Портал поставщиков",
            badge="ПП",
            color="#be123c",
            kind="Государственная",
            specialization="Малые закупки госзаказчиков",
            description="Портал закупок малого объёма у госзаказчиков: короткие процедуры "
            "без полноценных торгов, подходят небольшим компаниям.",
            url="https://zakupki.mos.ru/",
        ),
    ]
}

DIGITAL = {
    "Разработка сайтов",
    "Веб-приложения",
    "CRM и автоматизация",
    "Дизайн и маркетинг",
    "Мобильные приложения",
}
SOFTWARE = {
    "Разработка ПО",
    "Веб-приложения",
    "CRM и автоматизация",
    "Мобильные приложения",
    "Информационная безопасность",
    "Промышленное ПО",
}
SMALL_BUDGET = Decimal(600_000)  # small purchases and small digital projects
LARGE_BUDGET = Decimal(1_000_000)

RECOMMENDED = 60
POSSIBLE = 35


@dataclass
class Recommendation:
    platform: Platform
    score: int
    reasons: list[str] = field(default_factory=list)

    @property
    def level(self) -> str:
        if self.score >= RECOMMENDED:
            return "recommended"
        return "possible" if self.score >= POSSIBLE else "other"


def recommend(profile: CompanyProfile) -> list[Recommendation]:
    """Score every platform on several company traits, not on the industry alone."""
    cats = profile_categories(profile)
    gov = "gov" in profile.customer_types
    commercial = "commercial" in profile.customer_types
    low = profile.nmck_min if profile.nmck_min is not None else Decimal(0)
    high = profile.nmck_max
    digital = sorted(cats & DIGITAL)
    software = sorted(cats & SOFTWARE)
    out: dict[str, Recommendation] = {pid: Recommendation(p, 0) for pid, p in PLATFORMS.items()}

    def add(pid: str, points: int, reason: str) -> None:
        out[pid].score += points
        out[pid].reasons.append(reason)

    # Workspace: digital work for business customers, small and medium budgets
    if digital:
        add(
            "workspace",
            45,
            f"Здесь публикуют проекты по вашим услугам: {', '.join(digital).lower()}",
        )
    if commercial:
        add("workspace", 15, "Заказчики — бизнес, а вы работаете с коммерческими заказчиками")
    if low <= SMALL_BUDGET:
        add("workspace", 10, "Типичные бюджеты — сотни тысяч рублей, это ваш диапазон")
    if profile.remote_ok:
        add("workspace", 5, "Многие проекты можно вести удалённо")

    # B2B-Center: software and other industries, commercial and 223-FZ customers
    if software:
        add("b2b-center", 35, f"Есть рубрика по разработке ПО: {', '.join(software).lower()}")
    if commercial:
        add("b2b-center", 15, "Коммерческие закупки компаний")
    if gov:
        add("b2b-center", 10, "Закупки госкомпаний по 223-ФЗ")
    if high is None or high >= LARGE_BUDGET:
        add("b2b-center", 5, "Встречаются крупные контракты — от миллиона рублей")

    # EIS: every state purchase is published here
    if gov:
        add("eis", 50, "Вы готовы работать с госзаказчиками: все их закупки публикуются в ЕИС")
        if profile.licenses:
            add(
                "eis",
                10,
                f"Ваши лицензии ({', '.join(profile.licenses)}) нужны во многих госзакупках",
            )
        if high is None or high >= Decimal(300_000):
            add("eis", 10, "Госконтракты часто от сотен тысяч рублей")

    # Portal of suppliers: small purchases of state customers
    if gov:
        add("zakupki-mos", 35, "Малые закупки госзаказчиков без сложных торгов")
        if low <= SMALL_BUDGET:
            add("zakupki-mos", 20, "Подходит под небольшие бюджеты вашей компании")
        if not profile.regions or "77" in profile.regions or "50" in profile.regions:
            add("zakupki-mos", 5, "Много заказчиков из Москвы и области")

    # universal platforms
    if gov:
        add("rts-tender", 25, "Торги по 44-ФЗ и 223-ФЗ")
    if commercial:
        add("rts-tender", 10, "Есть и коммерческие закупки")
        add("fabrikant", 25, "Коммерческие закупки компаний")
    if gov:
        add("fabrikant", 10, "Закупки по 223-ФЗ")
    if high is None or high >= LARGE_BUDGET:
        add("rts-tender", 10, "Много контрактов от миллиона рублей")
        add("fabrikant", 10, "Много контрактов от миллиона рублей")
    if not software and not digital:
        add("rts-tender", 10, "Универсальная площадка: подходит для любой отрасли")
        add("fabrikant", 10, "Универсальная площадка: подходит для любой отрасли")

    return sorted(out.values(), key=lambda r: (-r.score, r.platform.name))
