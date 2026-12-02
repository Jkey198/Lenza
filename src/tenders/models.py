"""Domain models shared by all pipeline stages."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field, computed_field, field_validator


class Law(StrEnum):
    FZ44 = "44-FZ"
    FZ223 = "223-FZ"
    COMMERCIAL = "commercial"


class DocumentRef(BaseModel):
    """Attached documentation file; `path` is relative to the source's document root."""

    name: str
    path: str | None = None
    url: str | None = None


class Requirement(BaseModel):
    """A requirement as stated by the customer, with where it was taken from."""

    text: str
    source: str = ""
    # False when the text is a short retelling rather than a verbatim quote
    verbatim: bool = True


class Tender(BaseModel):
    """Normalized procurement notice, independent of the source format."""

    source: str
    number: str
    law: Law
    title: str
    description: str = ""
    customer: str
    region_code: str | None = None
    region_name: str | None = None
    okpd2: list[str] = Field(default_factory=list)
    nmck: Decimal | None = None
    currency: str = "RUB"
    published_at: datetime
    # None when the platform does not state it ("Подать заявку до: -")
    deadline_at: datetime | None = None
    method: str = ""
    bid_security_percent: float | None = None
    contract_security_percent: float | None = None
    url: str | None = None
    documents: list[DocumentRef] = Field(default_factory=list)
    status: str = "open"
    synthetic: bool = False
    # marketplace where the tender was found (see tenders.platforms), and the kind of work
    platform: str = ""
    category: str = ""
    price_min: Decimal | None = None
    price_text: str = ""  # as written on the platform: "до 400 000", "300 000 - 700 000"
    remote: bool | None = None
    requirements: list[Requirement] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)  # data gaps and contradictions, for people
    # machine-readable gaps: budget_conflict, requirements_not_loaded, tz_after_nda
    gaps: list[str] = Field(default_factory=list)
    source_note: str = ""  # where and when the data was taken

    @computed_field
    @property
    def id(self) -> str:
        return f"{self.source}:{self.number}"

    def days_to_deadline(self, now: datetime) -> float | None:
        if self.deadline_at is None:
            return None
        return (self.deadline_at - now).total_seconds() / 86400


class MarkStatus(StrEnum):
    """User decision about a tender within a profile (CJM step 6)."""

    FAVORITE = "favorite"
    PARTICIPATE = "participate"
    SKIP = "skip"


MARK_LABELS: dict[str, str] = {
    MarkStatus.FAVORITE: "В избранном",
    MarkStatus.PARTICIPATE: "Участвуем",
    MarkStatus.SKIP: "Не участвуем",
}


class Constraints(BaseModel):
    max_bid_security_percent: float | None = None
    max_contract_security_percent: float | None = None


CUSTOMER_TYPES: dict[str, str] = {"commercial": "Коммерческие заказчики", "gov": "Госзаказчики"}


class CompanyProfile(BaseModel):
    """What the company does and can do; drives platform choice, matching and filters.

    Four blocks (docs/tenders_prototype plan, section 2): main info, competences,
    capacity, limitations. `niche` is shown as "Специализация".
    """

    id: str
    name: str
    # main info
    industry: str = ""
    niche: str = ""
    description: str = ""
    # competences
    services: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    experience_years: float | None = Field(default=None, ge=0, le=100)
    # largest completed contract of similar work: customers often require one "не менее N руб."
    max_contract_value: Decimal | None = Field(default=None, ge=0)
    portfolio: str = ""
    # capacity
    employees: int | None = Field(default=None, ge=0)
    resources: str = ""
    remote_ok: bool = True
    customer_types: list[str] = Field(default_factory=lambda: ["commercial", "gov"])
    # limitations
    licenses: list[str] = Field(default_factory=list)
    requires_advance: bool = False
    unacceptable_conditions: list[str] = Field(default_factory=list)
    # category filter for state procurement (OKPD2 / keywords)
    okpd2: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    stop_words: list[str] = Field(default_factory=list)
    regions: list[str] = Field(default_factory=list)
    laws: list[Law] = Field(default_factory=list)
    nmck_min: Decimal | None = None
    nmck_max: Decimal | None = None
    min_days_to_deadline: int = 0
    capabilities: list[str] = Field(default_factory=list)
    constraints: Constraints = Field(default_factory=Constraints)
    score_threshold: int = Field(default=70, ge=0, le=100)

    @field_validator("regions")
    @classmethod
    def _sorted_regions(cls, value: list[str]) -> list[str]:
        # order carries no meaning; a stable order keeps the cache hash stable
        return sorted(set(value))


class PrefilterResult(BaseModel):
    passed: bool
    matched_okpd2: list[str] = Field(default_factory=list)
    matched_keywords: list[str] = Field(default_factory=list)
    rejections: list[str] = Field(default_factory=list)
    rejection_codes: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


SUMMARY_FIELDS: dict[str, str] = {
    "subject": "Предмет и объём",
    "terms": "Сроки исполнения",
    "requirements": "Требования к участнику",
    "bid_security": "Обеспечение заявки",
    "contract_security": "Обеспечение контракта",
    "payment": "Условия оплаты",
    "penalties": "Штрафы и неустойки",
    "pitfalls": "Подводные камни",
}

NOT_FOUND_TEXT = "в документации не найдено"


class SourceRef(BaseModel):
    file: str
    section: str


class SummaryItem(BaseModel):
    field: str
    text: str
    quote: str
    source: SourceRef


class SummaryDraft(BaseModel):
    """Raw LLM output before grounding checks."""

    items: list[SummaryItem] = Field(default_factory=list)


class Summary(BaseModel):
    """Grounded summary: every item is backed by a verbatim quote from a document."""

    items: list[SummaryItem] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    dropped_items: int = 0

    def by_field(self) -> dict[str, list[SummaryItem]]:
        grouped: dict[str, list[SummaryItem]] = {key: [] for key in SUMMARY_FIELDS}
        for item in self.items:
            grouped.setdefault(item.field, []).append(item)
        return grouped
