"""Filtered, sorted, paginated tender lists for the site and the API."""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from tenders.db.repo import row_to_tender, to_utc
from tenders.db.tables import ScoreRow, TenderMarkRow, TenderRow
from tenders.models import Law, MarkStatus, PrefilterResult, Tender
from tenders.text import norm

UNMARKED = "none"


class SortKey(StrEnum):
    SCORE = "score"
    DEADLINE = "deadline"
    NMCK = "nmck"
    PUBLISHED = "published"


SORT_LABELS: dict[str, str] = {
    SortKey.SCORE: "по оценке",
    SortKey.DEADLINE: "по сроку подачи",
    SortKey.NMCK: "по НМЦК",
    SortKey.PUBLISHED: "сначала новые",
}


class TenderQuery(BaseModel):
    """List filters. Profile-only fields are ignored in the "all tenders" mode."""

    q: str = ""
    laws: list[Law] = Field(default_factory=list)
    regions: list[str] = Field(default_factory=list)
    nmck_min: Decimal | None = Field(default=None, ge=0)
    nmck_max: Decimal | None = Field(default=None, ge=0)
    min_days_left: int | None = Field(default=None, ge=0, le=365)
    max_days_left: int | None = Field(default=None, ge=0, le=365)
    # profile mode
    min_score: int | None = Field(default=None, ge=0, le=100)
    statuses: list[str] = Field(default_factory=list)  # MarkStatus values + "none"
    only_new: bool = False
    include_rejected: bool = False
    sort: SortKey = SortKey.SCORE
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=25, ge=1, le=100)


@dataclass
class SearchItem:
    tender: Tender
    score: ScoreRow | None = None
    mark: TenderMarkRow | None = None
    is_new: bool = False

    @property
    def prefilter(self) -> PrefilterResult | None:
        return PrefilterResult.model_validate(self.score.prefilter) if self.score else None


@dataclass
class SearchResult:
    items: list[SearchItem]
    total: int
    page: int
    per_page: int

    @property
    def pages(self) -> int:
        return max(1, math.ceil(self.total / self.per_page))


def search_tenders(
    session: Session,
    query: TenderQuery,
    now: datetime,
    *,
    profile_id: str | None = None,
    new_since: datetime | None = None,
) -> SearchResult:
    """Open tenders matching `query`; with a profile, joined with its scores and marks."""
    now_utc = to_utc(now)
    if profile_id:
        stmt = (
            select(TenderRow, ScoreRow, TenderMarkRow)
            .join(
                ScoreRow,
                and_(ScoreRow.tender_id == TenderRow.id, ScoreRow.profile_id == profile_id),
            )
            .outerjoin(
                TenderMarkRow,
                and_(
                    TenderMarkRow.tender_id == TenderRow.id,
                    TenderMarkRow.profile_id == profile_id,
                ),
            )
        )
    else:
        stmt = select(TenderRow)
    stmt = stmt.where(TenderRow.deadline_at > now_utc, TenderRow.status == "open")

    for word in norm(query.q).split():
        stmt = stmt.where(TenderRow.search_text.contains(word, autoescape=True))
    if query.laws:
        stmt = stmt.where(TenderRow.law.in_([law.value for law in query.laws]))
    if query.regions:
        stmt = stmt.where(TenderRow.region_code.in_(query.regions))
    if query.nmck_min is not None:
        stmt = stmt.where(TenderRow.nmck >= query.nmck_min)
    if query.nmck_max is not None:
        stmt = stmt.where(TenderRow.nmck <= query.nmck_max)
    if query.min_days_left is not None:
        stmt = stmt.where(TenderRow.deadline_at >= now_utc + timedelta(days=query.min_days_left))
    if query.max_days_left is not None:
        stmt = stmt.where(TenderRow.deadline_at <= now_utc + timedelta(days=query.max_days_left))

    if profile_id:
        if not query.include_rejected:
            stmt = stmt.where(ScoreRow.prefilter_passed.is_(True))
        if query.min_score is not None:
            stmt = stmt.where(ScoreRow.score >= query.min_score)
        stmt = stmt.where(_status_filter(query.statuses))
        if query.only_new and new_since is not None:
            stmt = stmt.where(ScoreRow.created_at > new_since)

    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    stmt = stmt.order_by(*_order(query.sort, bool(profile_id)))
    stmt = stmt.offset((query.page - 1) * query.per_page).limit(query.per_page)

    items: list[SearchItem] = []
    for row in session.execute(stmt).all():
        if profile_id:
            tender_row, score, mark = row
            is_new = bool(new_since and to_utc(score.created_at) > new_since)
            items.append(SearchItem(row_to_tender(tender_row), score, mark, is_new))
        else:
            items.append(SearchItem(row_to_tender(row[0])))
    return SearchResult(items, total, query.page, query.per_page)


def open_regions(session: Session, now: datetime) -> list[tuple[str, str]]:
    """Regions that currently have open tenders: (code, name) for filter checkboxes."""
    rows = session.execute(
        select(TenderRow.region_code, func.max(TenderRow.region_name))
        .where(TenderRow.deadline_at > to_utc(now), TenderRow.region_code.is_not(None))
        .group_by(TenderRow.region_code)
        .order_by(TenderRow.region_code)
    ).all()
    return [(code, name or code) for code, name in rows]


def _status_filter(statuses: list[str]):
    """No statuses: everything except "skip". Otherwise exactly the chosen ones."""
    if not statuses:
        return or_(TenderMarkRow.status.is_(None), TenderMarkRow.status != MarkStatus.SKIP.value)
    conditions = []
    chosen = [s for s in statuses if s in {m.value for m in MarkStatus}]
    if chosen:
        conditions.append(TenderMarkRow.status.in_(chosen))
    if UNMARKED in statuses:
        conditions.append(TenderMarkRow.status.is_(None))
    return or_(*conditions) if conditions else TenderMarkRow.status.is_(None)


def _order(sort: SortKey, with_profile: bool) -> list:
    if sort is SortKey.SCORE and with_profile:
        return [
            ScoreRow.prefilter_passed.desc(),
            ScoreRow.score.desc().nulls_last(),
            TenderRow.deadline_at.asc(),
        ]
    if sort is SortKey.DEADLINE:
        return [TenderRow.deadline_at.asc(), TenderRow.id]
    if sort is SortKey.NMCK:
        return [TenderRow.nmck.desc().nulls_last(), TenderRow.id]
    # PUBLISHED, and SCORE without a profile
    return [TenderRow.published_at.desc(), TenderRow.id]
