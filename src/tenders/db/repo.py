"""Data access helpers. All datetimes are stored and compared in UTC."""

import secrets
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from tenders.config import MSK
from tenders.db.tables import (
    NotificationRow,
    ParticipationRow,
    ProfileRow,
    ScoreRow,
    SubscriptionRow,
    SummaryRow,
    TenderMarkRow,
    TenderRow,
)
from tenders.models import (
    CompanyProfile,
    DocumentRef,
    Law,
    MarkStatus,
    PrefilterResult,
    Summary,
    Tender,
)
from tenders.profiles import load_profiles
from tenders.text import norm

if TYPE_CHECKING:
    from tenders.matching import MatchResult


def to_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


# --- tenders -------------------------------------------------------------------------------


def upsert_tender(session: Session, tender: Tender, raw: dict | None = None) -> bool:
    """Insert or update a tender by (source, number). Returns True if it is new."""
    row = session.get(TenderRow, tender.id)
    is_new = row is None
    if row is None:
        row = TenderRow(id=tender.id, source=tender.source, number=tender.number)
        session.add(row)
    row.law = tender.law.value
    row.title = tender.title
    row.description = tender.description
    row.customer = tender.customer
    row.region_code = tender.region_code
    row.region_name = tender.region_name
    row.okpd2 = list(tender.okpd2)
    row.nmck = tender.nmck
    row.currency = tender.currency
    row.published_at = to_utc(tender.published_at)
    row.deadline_at = to_utc(tender.deadline_at) if tender.deadline_at else None
    row.method = tender.method
    row.bid_security_percent = tender.bid_security_percent
    row.contract_security_percent = tender.contract_security_percent
    row.url = tender.url
    row.documents = [doc.model_dump() for doc in tender.documents]
    row.status = tender.status
    row.synthetic = tender.synthetic
    row.raw = raw or {}
    row.platform = tender.platform
    row.category = tender.category
    row.remote = tender.remote
    row.extra = {
        "price_min": None if tender.price_min is None else str(tender.price_min),
        "price_text": tender.price_text,
        "requirements": [r.model_dump() for r in tender.requirements],
        "warnings": tender.warnings,
        "gaps": tender.gaps,
        "source_note": tender.source_note,
    }
    row.search_text = tender_search_text(tender)
    return is_new


def tender_search_text(tender: Tender) -> str:
    return norm(
        f"{tender.number} {tender.title} {tender.description} {tender.customer} "
        f"{tender.region_name or ''}"
    )


def is_open(now: datetime):
    """SQL condition: still accepting bids (no stated deadline counts as open)."""
    return or_(TenderRow.deadline_at.is_(None), TenderRow.deadline_at > to_utc(now))


def row_to_tender(row: TenderRow) -> Tender:
    extra = row.extra or {}
    return Tender(
        source=row.source,
        number=row.number,
        law=Law(row.law),
        title=row.title,
        description=row.description,
        customer=row.customer,
        region_code=row.region_code,
        region_name=row.region_name,
        okpd2=list(row.okpd2 or []),
        nmck=row.nmck,
        currency=row.currency,
        # stored in UTC, shown in Moscow time like on the EIS
        published_at=to_utc(row.published_at).astimezone(MSK),
        deadline_at=to_utc(row.deadline_at).astimezone(MSK) if row.deadline_at else None,
        method=row.method,
        bid_security_percent=row.bid_security_percent,
        contract_security_percent=row.contract_security_percent,
        url=row.url,
        documents=[DocumentRef(**doc) for doc in row.documents or []],
        status=row.status,
        synthetic=row.synthetic,
        platform=row.platform or "",
        category=row.category or "",
        price_min=extra.get("price_min"),
        price_text=extra.get("price_text", ""),
        remote=row.remote,
        requirements=extra.get("requirements", []),
        warnings=extra.get("warnings", []),
        gaps=extra.get("gaps", []),
        source_note=extra.get("source_note", ""),
    )


def get_tender(session: Session, tender_id: str) -> Tender | None:
    row = session.get(TenderRow, tender_id)
    return row_to_tender(row) if row else None


def open_tenders(session: Session, now: datetime) -> list[Tender]:
    """Tenders still accepting bids."""
    rows = session.scalars(
        select(TenderRow)
        .where(is_open(now), TenderRow.status == "open")
        .order_by(TenderRow.published_at.desc())
    )
    return [row_to_tender(row) for row in rows]


# --- scores --------------------------------------------------------------------------------


def get_score(session: Session, tender_id: str, profile_id: str) -> ScoreRow | None:
    return session.scalar(
        select(ScoreRow).where(ScoreRow.tender_id == tender_id, ScoreRow.profile_id == profile_id)
    )


def save_match(
    session: Session,
    *,
    tender_id: str,
    profile_id: str,
    profile_hash: str,
    result: "MatchResult",
) -> ScoreRow:
    """Store the explainable match; `prefilter_passed` means "not ruled out"."""
    from tenders.matching import Verdict

    row = get_score(session, tender_id, profile_id)
    if row is None:
        row = ScoreRow(tender_id=tender_id, profile_id=profile_id)
        session.add(row)
    ruled_out = result.verdict == Verdict.NO
    row.profile_hash = profile_hash
    row.prompt_version = result.version
    row.prefilter_passed = not ruled_out
    row.prefilter = PrefilterResult(
        passed=not ruled_out,
        rejections=(result.stop_factors or [result.verdict_reason]) if ruled_out else [],
    ).model_dump()
    row.score = result.score
    row.verdict = result.verdict.value
    row.details = result.model_dump(mode="json")
    row.reasons = result.reasons
    row.red_flags = result.risks
    row.provider = "rules"
    row.created_at = datetime.now(UTC)
    return row


@dataclass
class RankedTender:
    tender: Tender
    score: ScoreRow
    # when the tender first appeared in our DB: "new since you subscribed"
    first_seen: datetime | None = None

    @property
    def prefilter(self) -> PrefilterResult:
        return PrefilterResult.model_validate(self.score.prefilter)


def ranked_tenders(
    session: Session,
    profile_id: str,
    now: datetime,
    *,
    include_rejected: bool = False,
    min_score: int | None = None,
    limit: int | None = None,
) -> list[RankedTender]:
    """Open tenders for a profile, best score first; prefilter rejects go last."""
    query = (
        select(TenderRow, ScoreRow)
        .join(ScoreRow, ScoreRow.tender_id == TenderRow.id)
        .where(ScoreRow.profile_id == profile_id, is_open(now))
    )
    if not include_rejected:
        query = query.where(ScoreRow.prefilter_passed.is_(True))
    if min_score is not None:
        query = query.where(ScoreRow.score >= min_score)
    query = query.order_by(
        ScoreRow.prefilter_passed.desc(),
        ScoreRow.score.desc().nulls_last(),
        TenderRow.deadline_at.asc().nulls_last(),
    )
    if limit is not None:
        query = query.limit(limit)
    return [
        RankedTender(row_to_tender(t), s, t.created_at) for t, s in session.execute(query).all()
    ]


# --- summaries -----------------------------------------------------------------------------


def get_summary(session: Session, tender_id: str, prompt_version: str) -> Summary | None:
    row = session.scalar(
        select(SummaryRow).where(
            SummaryRow.tender_id == tender_id, SummaryRow.prompt_version == prompt_version
        )
    )
    return Summary.model_validate(row.data) if row else None


def get_latest_summary(session: Session, tender_id: str) -> Summary | None:
    row = session.scalar(
        select(SummaryRow)
        .where(SummaryRow.tender_id == tender_id)
        .order_by(SummaryRow.created_at.desc())
        .limit(1)
    )
    return Summary.model_validate(row.data) if row else None


def save_summary(
    session: Session, tender_id: str, prompt_version: str, summary: Summary, provider: str
) -> None:
    session.add(
        SummaryRow(
            tender_id=tender_id,
            prompt_version=prompt_version,
            data=summary.model_dump(),
            provider=provider,
        )
    )


# --- profiles ------------------------------------------------------------------------------


def _row_to_profile(row: ProfileRow) -> CompanyProfile:
    return CompanyProfile.model_validate({**row.data, "id": row.id})


def list_profiles(session: Session) -> list[CompanyProfile]:
    rows = session.scalars(select(ProfileRow).order_by(ProfileRow.created_at, ProfileRow.id))
    return [_row_to_profile(row) for row in rows]


def get_profile(session: Session, profile_id: str) -> CompanyProfile | None:
    row = session.get(ProfileRow, profile_id)
    return _row_to_profile(row) if row else None


def get_profile_row(session: Session, profile_id: str) -> ProfileRow | None:
    return session.get(ProfileRow, profile_id)


def save_profile(
    session: Session, profile: CompanyProfile, owner_id: str | None = None
) -> ProfileRow:
    """Insert or update. `updated_at` moves only when the filter really changed."""
    data = profile.model_dump(mode="json", exclude={"id"})
    row = session.get(ProfileRow, profile.id)
    now = datetime.now(UTC)
    if row is None:
        row = ProfileRow(id=profile.id, owner_id=owner_id, data=data, created_at=now)
        row.updated_at = now
        session.add(row)
    elif row.data != data:
        row.data = data
        row.updated_at = now
    return row


def delete_profile(session: Session, profile_id: str) -> None:
    """Remove a profile with everything derived from it (scores, marks, subscriptions)."""
    for table in (ScoreRow, TenderMarkRow, SubscriptionRow, NotificationRow, ParticipationRow):
        session.execute(delete(table).where(table.profile_id == profile_id))
    session.execute(delete(ProfileRow).where(ProfileRow.id == profile_id))


def seed_profiles(session: Session, directory: Path, *, only_if_empty: bool = True) -> int:
    """Import YAML profiles (demo/initial data). Never overwrites profiles edited on the site."""
    if only_if_empty and session.scalar(select(func.count()).select_from(ProfileRow)):
        return 0
    added = 0
    for profile in load_profiles(directory):
        if session.get(ProfileRow, profile.id) is None:
            save_profile(session, profile)
            added += 1
    return added


def get_sources(session: Session, profile_id: str) -> list[str]:
    row = session.get(ProfileRow, profile_id)
    return list(row.sources or []) if row else []


def set_source(session: Session, profile_id: str, platform_id: str, selected: bool) -> list[str]:
    """Add or remove a platform in the company's own sources ("Мои площадки")."""
    row = session.get(ProfileRow, profile_id)
    if row is None:
        return []
    sources = [s for s in (row.sources or []) if s != platform_id]
    if selected:
        sources.append(platform_id)
    row.sources = sources  # new list: JSON columns track reassignment, not mutation
    return sources


def mark_rescored(session: Session, profile_id: str) -> None:
    row = session.get(ProfileRow, profile_id)
    if row:
        row.rescored_at = datetime.now(UTC)


def touch_viewed(session: Session, profile_id: str) -> datetime | None:
    """Set last_viewed_at to now and return the previous value (for "new" badges)."""
    row = session.get(ProfileRow, profile_id)
    if row is None:
        return None
    previous = row.last_viewed_at
    row.last_viewed_at = datetime.now(UTC)
    return to_utc(previous) if previous else None


def is_rescoring(row: ProfileRow) -> bool:
    return row.rescored_at is None or to_utc(row.rescored_at) < to_utc(row.updated_at)


# --- marks ---------------------------------------------------------------------------------


def get_mark(session: Session, tender_id: str, profile_id: str) -> TenderMarkRow | None:
    return session.scalar(
        select(TenderMarkRow).where(
            TenderMarkRow.tender_id == tender_id, TenderMarkRow.profile_id == profile_id
        )
    )


def set_mark(
    session: Session,
    tender_id: str,
    profile_id: str,
    status: MarkStatus | None,
    note: str | None = None,
) -> TenderMarkRow | None:
    """Set or clear a decision; an empty mark (no status, note or view) is deleted."""
    row = get_mark(session, tender_id, profile_id)
    note = (note if note is not None else (row.note if row else "")).strip()
    if status is None and not note and not (row and row.viewed_at):
        if row:
            session.delete(row)
        return None
    if row is None:
        row = TenderMarkRow(tender_id=tender_id, profile_id=profile_id)
        session.add(row)
    row.status = status.value if status else None
    row.note = note
    row.updated_at = datetime.now(UTC)
    return row


def mark_viewed(session: Session, tender_id: str, profile_id: str) -> None:
    """First opening of the analysis page: the tender stops being "new"."""
    row = get_mark(session, tender_id, profile_id)
    if row is None:
        row = TenderMarkRow(tender_id=tender_id, profile_id=profile_id, note="")
        session.add(row)
    if row.viewed_at is None:
        row.viewed_at = datetime.now(UTC)


def marks_for_profile(session: Session, profile_id: str) -> Sequence[TenderMarkRow]:
    return session.scalars(
        select(TenderMarkRow)
        .where(TenderMarkRow.profile_id == profile_id)
        .order_by(TenderMarkRow.tender_id)
    ).all()


# --- participation support --------------------------------------------------------------


def get_participation(session: Session, tender_id: str, profile_id: str) -> ParticipationRow:
    """Progress of preparing a bid; created empty on first access."""
    row = session.scalar(
        select(ParticipationRow).where(
            ParticipationRow.tender_id == tender_id, ParticipationRow.profile_id == profile_id
        )
    )
    if row is None:
        row = ParticipationRow(tender_id=tender_id, profile_id=profile_id, done=[], feedback="")
        session.add(row)
        session.flush()
    return row


def toggle_plan_item(
    session: Session, tender_id: str, profile_id: str, item_id: str, done: bool
) -> ParticipationRow:
    row = get_participation(session, tender_id, profile_id)
    items = [i for i in (row.done or []) if i != item_id]
    if done:
        items.append(item_id)
    row.done = items  # new list: JSON columns track reassignment, not mutation
    row.updated_at = datetime.now(UTC)
    return row


# --- subscriptions and notifications -------------------------------------------------------

TELEGRAM = "telegram"
EMAIL = "email"


def subscribe(
    session: Session, channel: str, target: str, profile_id: str, *, confirmed: bool
) -> tuple[SubscriptionRow, bool]:
    """Return (subscription, created). Re-subscribing keeps the existing token."""
    row = session.scalar(
        select(SubscriptionRow).where(
            SubscriptionRow.channel == channel,
            SubscriptionRow.target == target,
            SubscriptionRow.profile_id == profile_id,
        )
    )
    if row:
        if confirmed and not row.confirmed:
            row.confirmed, row.confirmed_at = True, datetime.now(UTC)
        return row, False
    row = SubscriptionRow(
        channel=channel,
        target=target,
        profile_id=profile_id,
        confirmed=confirmed,
        confirmed_at=datetime.now(UTC) if confirmed else None,
        token=secrets.token_urlsafe(24),
    )
    session.add(row)
    session.flush()
    return row, True


def get_subscription(session: Session, token: str) -> SubscriptionRow | None:
    return session.scalar(select(SubscriptionRow).where(SubscriptionRow.token == token))


def confirm_subscription(session: Session, token: str) -> SubscriptionRow | None:
    row = get_subscription(session, token)
    if row and not row.confirmed:
        row.confirmed, row.confirmed_at = True, datetime.now(UTC)
    return row


def unsubscribe_by_token(session: Session, token: str) -> SubscriptionRow | None:
    row = session.scalar(select(SubscriptionRow).where(SubscriptionRow.token == token))
    if row:
        session.delete(row)
    return row


def unsubscribe(session: Session, channel: str, target: str, profile_id: str | None = None) -> int:
    query = delete(SubscriptionRow).where(
        SubscriptionRow.channel == channel, SubscriptionRow.target == target
    )
    if profile_id:
        query = query.where(SubscriptionRow.profile_id == profile_id)
    return session.execute(query).rowcount or 0


def subscriptions(
    session: Session,
    *,
    channel: str | None = None,
    target: str | None = None,
    profile_id: str | None = None,
    confirmed_only: bool = True,
) -> Sequence[SubscriptionRow]:
    query = select(SubscriptionRow).order_by(SubscriptionRow.id)
    if channel is not None:
        query = query.where(SubscriptionRow.channel == channel)
    if target is not None:
        query = query.where(SubscriptionRow.target == target)
    if profile_id is not None:
        query = query.where(SubscriptionRow.profile_id == profile_id)
    if confirmed_only:
        query = query.where(SubscriptionRow.confirmed.is_(True))
    return session.scalars(query).all()


def enqueue_notification(
    session: Session, channel: str, target: str, tender_id: str, profile_id: str
) -> bool:
    exists = session.scalar(
        select(NotificationRow.id).where(
            NotificationRow.channel == channel,
            NotificationRow.target == target,
            NotificationRow.tender_id == tender_id,
            NotificationRow.profile_id == profile_id,
        )
    )
    if exists:
        return False
    session.add(
        NotificationRow(channel=channel, target=target, tender_id=tender_id, profile_id=profile_id)
    )
    return True


def pending_notifications(
    session: Session, channel: str, limit: int = 50
) -> Sequence[NotificationRow]:
    return session.scalars(
        select(NotificationRow)
        .where(NotificationRow.sent_at.is_(None), NotificationRow.channel == channel)
        .order_by(NotificationRow.id)
        .limit(limit)
    ).all()


def mark_sent(session: Session, notification_id: int) -> None:
    row = session.get(NotificationRow, notification_id)
    if row:
        row.sent_at = datetime.now(UTC)
