"""Filtered, sorted, paginated tender lists for the site and the API."""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from tenders.db.repo import is_open, row_to_tender, to_utc
from tenders.db.tables import ScoreRow, TenderMarkRow, TenderRow
from tenders.models import Law, MarkStatus, PrefilterResult, Tender
from tenders.text import norm

UNMARKED = "none"
NEW = "new"  # analysis page never opened
VIEWED = "viewed"


class SortKey(StrEnum):
    MATCH = "match"  # Подходит -> Проверить -> Не подходит, then by score
    SCORE = "score"
    DEADLINE = "deadline"
    NMCK = "nmck"
    PUBLISHED = "published"


SORT_LABELS: dict[str, str] = {
    SortKey.MATCH: "сначала подходящие",
    SortKey.SCORE: "по баллу",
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
    # MarkStatus values, "none" (no decision), "new" (not opened yet), "viewed"
    statuses: list[str] = Field(default_factory=list)
    verdicts: list[str] = Field(default_factory=list)  # fit / check / no
    platforms: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    # "moscow" (77, 50), "regions" (other or unknown), "remote"
    geo: list[str] = Field(default_factory=list)
    include_rejected: bool = False
    sort: SortKey = SortKey.MATCH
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

    @property
    def details(self) -> dict:
        return self.score.details if self.score else {}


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
    stmt = stmt.where(is_open(now), TenderRow.status == "open")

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
    if query.platforms:
        stmt = stmt.where(TenderRow.platform.in_(query.platforms))
    if query.categories:
        stmt = stmt.where(TenderRow.category.in_(query.categories))
    if query.geo:
        stmt = stmt.where(_geo_filter(query.geo))
    if query.max_days_left is not None:
        stmt = stmt.where(TenderRow.deadline_at <= now_utc + timedelta(days=query.max_days_left))

    if profile_id:
        if not query.include_rejected:
            stmt = stmt.where(ScoreRow.prefilter_passed.is_(True))
        if query.min_score is not None:
            stmt = stmt.where(ScoreRow.score >= query.min_score)
        if query.verdicts:
            stmt = stmt.where(ScoreRow.verdict.in_(query.verdicts))
        stmt = stmt.where(_status_filter(query.statuses))

    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    stmt = stmt.order_by(*_order(query.sort, bool(profile_id)))
    stmt = stmt.offset((query.page - 1) * query.per_page).limit(query.per_page)

    items: list[SearchItem] = []
    for row in session.execute(stmt).all():
        if profile_id:
            tender_row, score, mark = row
            is_new = mark is None or mark.viewed_at is None
            items.append(SearchItem(row_to_tender(tender_row), score, mark, is_new))
        else:
            items.append(SearchItem(row_to_tender(row[0])))
    return SearchResult(items, total, query.page, query.per_page)


@dataclass
class FeedStats:
    total: int
    fit: int
    check: int
    no: int
    updated_at: datetime | None


def feed_stats(
    session: Session, profile_id: str, now: datetime, platforms: list[str] | None = None
) -> FeedStats:
    """Header of "Подобрано для вашей компании": counts by verdict and last update."""
    stmt = (
        select(ScoreRow.verdict, func.count(), func.max(ScoreRow.created_at))
        .join(TenderRow, TenderRow.id == ScoreRow.tender_id)
        .outerjoin(
            TenderMarkRow,
            and_(TenderMarkRow.tender_id == TenderRow.id, TenderMarkRow.profile_id == profile_id),
        )
        .where(ScoreRow.profile_id == profile_id, is_open(now), TenderRow.status == "open")
        .where(_status_filter([]))
        .group_by(ScoreRow.verdict)
    )
    if platforms:
        stmt = stmt.where(TenderRow.platform.in_(platforms))
    counts, updated = {}, []
    for verdict, count, last in session.execute(stmt).all():
        counts[verdict] = count
        if last:
            updated.append(to_utc(last))
    return FeedStats(
        total=sum(counts.values()),
        fit=counts.get("fit", 0),
        check=counts.get("check", 0),
        no=counts.get("no", 0),
        updated_at=max(updated) if updated else None,
    )


def platform_counts(session: Session, now: datetime) -> dict[str, int]:
    rows = session.execute(
        select(TenderRow.platform, func.count())
        .where(is_open(now), TenderRow.status == "open")
        .group_by(TenderRow.platform)
    ).all()
    return {platform: count for platform, count in rows if platform}


def open_categories(session: Session, now: datetime) -> list[str]:
    rows = session.scalars(
        select(TenderRow.category)
        .where(is_open(now), TenderRow.category != "")
        .group_by(TenderRow.category)
        .order_by(TenderRow.category)
    )
    return list(rows)


def open_regions(session: Session, now: datetime) -> list[tuple[str, str]]:
    """Regions that currently have open tenders: (code, name) for filter checkboxes."""
    rows = session.execute(
        select(TenderRow.region_code, func.max(TenderRow.region_name))
        .where(is_open(now), TenderRow.region_code.is_not(None))
        .group_by(TenderRow.region_code)
        .order_by(TenderRow.region_code)
    ).all()
    return [(code, name or code) for code, name in rows]


def _status_filter(statuses: list[str]):
    """No statuses: everything except "skip". Otherwise any of the chosen ones."""
    not_skipped = or_(TenderMarkRow.status.is_(None), TenderMarkRow.status != MarkStatus.SKIP.value)
    if not statuses:
        return not_skipped
    conditions = []
    chosen = [s for s in statuses if s in {m.value for m in MarkStatus}]
    if chosen:
        conditions.append(TenderMarkRow.status.in_(chosen))
    if UNMARKED in statuses:
        conditions.append(TenderMarkRow.status.is_(None))
    if NEW in statuses:
        conditions.append(and_(TenderMarkRow.viewed_at.is_(None), not_skipped))
    if VIEWED in statuses:
        conditions.append(and_(TenderMarkRow.viewed_at.is_not(None), not_skipped))
    return or_(*conditions) if conditions else TenderMarkRow.status.is_(None)


MOSCOW = ("77", "50")


def _geo_filter(geo: list[str]):
    conditions = []
    if "moscow" in geo:
        conditions.append(TenderRow.region_code.in_(MOSCOW))
    if "regions" in geo:
        conditions.append(
            or_(TenderRow.region_code.is_(None), TenderRow.region_code.not_in(MOSCOW))
        )
    if "remote" in geo:
        conditions.append(TenderRow.remote.is_(True))
    return or_(*conditions) if conditions else TenderRow.id.is_not(None)


def _order(sort: SortKey, with_profile: bool) -> list:
    if sort is SortKey.MATCH and with_profile:
        rank = case((ScoreRow.verdict == "fit", 0), (ScoreRow.verdict == "check", 1), else_=2)
        return [rank, ScoreRow.score.desc().nulls_last(), TenderRow.deadline_at.asc().nulls_last()]
    if sort is SortKey.SCORE and with_profile:
        return [
            ScoreRow.prefilter_passed.desc(),
            ScoreRow.score.desc().nulls_last(),
            TenderRow.deadline_at.asc().nulls_last(),
        ]
    if sort is SortKey.DEADLINE:
        return [TenderRow.deadline_at.asc().nulls_last(), TenderRow.id]
    if sort is SortKey.NMCK:
        return [TenderRow.nmck.desc().nulls_last(), TenderRow.id]
    # PUBLISHED, and MATCH/SCORE without a profile
    return [TenderRow.published_at.desc(), TenderRow.id]
