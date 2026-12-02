"""SQLAlchemy tables. Keep in sync with alembic/versions."""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from tenders.db.base import Base, JsonType


def utcnow() -> datetime:
    return datetime.now(UTC)


class TenderRow(Base):
    __tablename__ = "tenders"
    __table_args__ = (UniqueConstraint("source", "number", name="uq_tenders_source_number"),)

    id: Mapped[str] = mapped_column(String(200), primary_key=True)
    source: Mapped[str] = mapped_column(String(50))
    number: Mapped[str] = mapped_column(String(100))
    law: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text, default="")
    customer: Mapped[str] = mapped_column(Text)
    region_code: Mapped[str | None] = mapped_column(String(10))
    region_name: Mapped[str | None] = mapped_column(String(200))
    okpd2: Mapped[list] = mapped_column(JsonType, default=list)
    nmck: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    currency: Mapped[str] = mapped_column(String(3), default="RUB")
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    method: Mapped[str] = mapped_column(String(200), default="")
    bid_security_percent: Mapped[float | None] = mapped_column(Float)
    contract_security_percent: Mapped[float | None] = mapped_column(Float)
    url: Mapped[str | None] = mapped_column(Text)
    documents: Mapped[list] = mapped_column(JsonType, default=list)
    status: Mapped[str] = mapped_column(String(30), default="open")
    synthetic: Mapped[bool] = mapped_column(Boolean, default=False)
    raw: Mapped[dict] = mapped_column(JsonType, default=dict)
    platform: Mapped[str] = mapped_column(String(50), default="", index=True)
    category: Mapped[str] = mapped_column(String(100), default="")
    remote: Mapped[bool | None] = mapped_column(Boolean)
    # price_min, price_text, requirements, warnings, source_note
    extra: Mapped[dict] = mapped_column(JsonType, default=dict)
    # normalized number/title/description/customer for case-insensitive Cyrillic search
    search_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class ProfileRow(Base):
    """Company profile edited on the site; `data` is a CompanyProfile without id."""

    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    # reserved for accounts: profiles are shared while there is no login
    owner_id: Mapped[str | None] = mapped_column(String(100), index=True)
    data: Mapped[dict] = mapped_column(JsonType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    rescored_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # platforms the company chose on "Мои площадки" (ids from tenders.platforms)
    sources: Mapped[list] = mapped_column(JsonType, default=list)


class TenderMarkRow(Base):
    """User decision about a tender within a profile: favorite / participate / skip."""

    __tablename__ = "tender_marks"
    __table_args__ = (UniqueConstraint("tender_id", "profile_id", name="uq_marks_tender_profile"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tender_id: Mapped[str] = mapped_column(ForeignKey("tenders.id", ondelete="CASCADE"))
    profile_id: Mapped[str] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[str | None] = mapped_column(String(20))
    note: Mapped[str] = mapped_column(Text, default="")
    # first time the analysis page was opened: "Новые" vs "Просмотренные"
    viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ScoreRow(Base):
    """Prefilter + LLM result per (tender, profile); doubles as the LLM cache."""

    __tablename__ = "scores"
    __table_args__ = (UniqueConstraint("tender_id", "profile_id", name="uq_scores_tender_profile"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tender_id: Mapped[str] = mapped_column(ForeignKey("tenders.id", ondelete="CASCADE"))
    profile_id: Mapped[str] = mapped_column(String(100), index=True)
    # cache key parts: recompute when the profile or the prompt changes
    profile_hash: Mapped[str] = mapped_column(String(64))
    prompt_version: Mapped[str] = mapped_column(String(50))
    prefilter_passed: Mapped[bool] = mapped_column(Boolean)
    prefilter: Mapped[dict] = mapped_column(JsonType, default=dict)
    score: Mapped[int | None] = mapped_column(Integer)
    # fit / check / no, plus criteria, checks and evidence (tenders.matching.MatchResult)
    verdict: Mapped[str | None] = mapped_column(String(10), index=True)
    details: Mapped[dict] = mapped_column(JsonType, default=dict)
    reasons: Mapped[list] = mapped_column(JsonType, default=list)
    red_flags: Mapped[list] = mapped_column(JsonType, default=list)
    provider: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SummaryRow(Base):
    __tablename__ = "summaries"
    __table_args__ = (
        UniqueConstraint("tender_id", "prompt_version", name="uq_summaries_tender_prompt"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tender_id: Mapped[str] = mapped_column(ForeignKey("tenders.id", ondelete="CASCADE"))
    prompt_version: Mapped[str] = mapped_column(String(50))
    data: Mapped[dict] = mapped_column(JsonType)
    provider: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ParticipationRow(Base):
    """Progress of preparing a bid: checked plan items, edited letter, outcome and feedback."""

    __tablename__ = "participation_plans"
    __table_args__ = (
        UniqueConstraint("tender_id", "profile_id", name="uq_participation_tender_profile"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tender_id: Mapped[str] = mapped_column(ForeignKey("tenders.id", ondelete="CASCADE"))
    profile_id: Mapped[str] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True
    )
    done: Mapped[list] = mapped_column(JsonType, default=list)  # PlanItem ids
    letter: Mapped[str | None] = mapped_column(Text)  # None: use the generated draft
    outcome: Mapped[str | None] = mapped_column(String(20))
    feedback: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SubscriptionRow(Base):
    """Notification channel subscription. Stores only the address (chat id or email)."""

    __tablename__ = "subscriptions"
    __table_args__ = (
        UniqueConstraint("channel", "target", "profile_id", name="uq_subscriptions_target"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    channel: Mapped[str] = mapped_column(String(20))
    target: Mapped[str] = mapped_column(String(320))
    profile_id: Mapped[str] = mapped_column(String(100), index=True)
    # email needs double opt-in; telegram is confirmed by the user writing to the bot
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    token: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # last confirmation email; throttles resends so the form cannot be used to spam
    confirm_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class NotificationRow(Base):
    """Outbox: the pipeline enqueues, channel workers (app for email, bot for telegram) send."""

    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint(
            "channel", "target", "tender_id", "profile_id", name="uq_notifications_target"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    channel: Mapped[str] = mapped_column(String(20))
    target: Mapped[str] = mapped_column(String(320))
    tender_id: Mapped[str] = mapped_column(ForeignKey("tenders.id", ondelete="CASCADE"))
    profile_id: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
