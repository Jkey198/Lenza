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
    deadline_at: datetime
    method: str = ""
    bid_security_percent: float | None = None
    contract_security_percent: float | None = None
    url: str | None = None
    documents: list[DocumentRef] = Field(default_factory=list)
    status: str = "open"
    synthetic: bool = False

    @computed_field
    @property
    def id(self) -> str:
        return f"{self.source}:{self.number}"

    def days_to_deadline(self, now: datetime) -> float:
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


class CompanyProfile(BaseModel):
    """Company profile: it *is* the category filter (no global niche, see docs/decisions.md)."""

    id: str
    name: str
    niche: str = ""
    description: str = ""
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


class RelevanceScore(BaseModel):
    """LLM verdict on how well a tender fits a profile."""

    score: int = Field(ge=0, le=100)
    reasons: list[str] = Field(min_length=1, max_length=5)
    red_flags: list[str] = Field(default_factory=list, max_length=10)


SUMMARY_FIELDS: dict[str, str] = {
    "subject": "Предмет и объём",
    "terms": "Сроки исполнения",
    "requirements": "Требования к участнику",
    "bid_security": "Обеспечение заявки",
    "contract_security": "Обеспечение контракта",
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
