"""Email content (Jinja templates, HTML autoescaped) and the email outbox worker."""

import logging
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session, sessionmaker

from tenders.config import Settings
from tenders.db import repo
from tenders.db.tables import SubscriptionRow
from tenders.models import CompanyProfile
from tenders.notify.email import Email, EmailSender

log = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
CONFIRM_RESEND_AFTER = timedelta(minutes=10)
DIGEST_LIMIT = 10

_ENV = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"),
    autoescape=select_autoescape(["html"]),
    trim_blocks=True,
    lstrip_blocks=True,
)
_ENV.filters["money"] = lambda v: (
    "не указана" if v is None else f"{v:,.0f}".replace(',', ' ') + " ₽"
)


def normalize_email(value: str) -> str | None:
    value = value.strip()
    if len(value) > 254 or not EMAIL_RE.match(value):
        return None
    local, domain = value.rsplit("@", 1)
    return f"{local}@{domain.lower()}"


def _render(name: str, subject: str, to: str, unsubscribe_url: str | None, **context) -> Email:
    context.update(unsubscribe_url=unsubscribe_url)
    return Email(
        to=to,
        subject=subject,
        text=_ENV.get_template(f"{name}.txt").render(**context),
        html=_ENV.get_template(f"{name}.html").render(**context),
        unsubscribe_url=unsubscribe_url,
    )


def _links(settings: Settings, sub: SubscriptionRow) -> tuple[str, str]:
    base = settings.web_base_url.rstrip('/')
    return (
        f"{base}/subscriptions/confirm/{sub.token}",
        f"{base}/subscriptions/unsubscribe/{sub.token}",
    )


def confirm_email(settings: Settings, sub: SubscriptionRow, profile: CompanyProfile) -> Email:
    confirm_url, _ = _links(settings, sub)
    return _render(
        "confirm",
        f"Подтвердите подписку на подборку «{profile.name}»",
        sub.target,
        None,
        profile=profile,
        confirm_url=confirm_url,
    )


def tender_email(
    settings: Settings, sub: SubscriptionRow, item: repo.RankedTender, profile: CompanyProfile
) -> Email:
    _, unsubscribe_url = _links(settings, sub)
    card_url = f"{settings.web_base_url.rstrip('/')}/tenders/{item.tender.id}?profile={profile.id}"
    return _render(
        "tender",
        f"{item.score.score}/100 · {item.tender.title[:90]}",
        sub.target,
        unsubscribe_url,
        profile=profile,
        tender=item.tender,
        score=item.score,
        card_url=card_url,
        now=settings.now(),
    )


def digest_email(
    settings: Settings,
    sub: SubscriptionRow,
    items: list[repo.RankedTender],
    profile: CompanyProfile,
) -> Email:
    _, unsubscribe_url = _links(settings, sub)
    now = settings.now()
    return _render(
        "digest",
        f"Подборка «{profile.name}» на {now:%d.%m.%Y}: {len(items)}",
        sub.target,
        unsubscribe_url,
        profile=profile,
        items=items,
        base_url=settings.web_base_url.rstrip('/'),
        now=now,
    )


def request_subscription(
    session: Session,
    settings: Settings,
    sender: EmailSender,
    email: str,
    profile: CompanyProfile,
) -> None:
    """Double opt-in: create an unconfirmed subscription and (re)send the confirmation.

    The caller shows the same message whatever happened, so the form does not reveal
    which addresses are subscribed; resends are throttled to stop it being used for spam.
    """
    sub, _ = repo.subscribe(session, repo.EMAIL, email, profile.id, confirmed=False)
    now = datetime.now(UTC)
    if sub.confirmed:
        return
    if sub.confirm_sent_at and now - repo.to_utc(sub.confirm_sent_at) < CONFIRM_RESEND_AFTER:
        return
    sender.send(confirm_email(settings, sub, profile))
    sub.confirm_sent_at = now


def send_pending_emails(
    settings: Settings, sessions: sessionmaker[Session], sender: EmailSender
) -> int:
    """Outbox worker for the email channel (runs in the app scheduler)."""
    sent = 0
    with sessions() as session:
        profiles = {p.id: p for p in repo.list_profiles(session)}
        for note in repo.pending_notifications(session, repo.EMAIL):
            sub = next(
                iter(
                    repo.subscriptions(
                        session, channel=repo.EMAIL, target=note.target, profile_id=note.profile_id
                    )
                ),
                None,
            )
            score = repo.get_score(session, note.tender_id, note.profile_id)
            tender = repo.get_tender(session, note.tender_id)
            profile = profiles.get(note.profile_id)
            if sub and score and tender and profile and score.score is not None:
                item = repo.RankedTender(tender, score)
                try:
                    sender.send(tender_email(settings, sub, item, profile))
                    sent += 1
                except OSError as exc:
                    log.warning("email to %s failed, will retry: %s", note.target, exc)
                    continue
            # unsubscribed or stale entries are closed without sending
            repo.mark_sent(session, note.id)
            session.commit()
    return sent


def send_email_digest(
    settings: Settings, sessions: sessionmaker[Session], sender: EmailSender
) -> int:
    """Daily digest: best open tenders per confirmed email subscription."""
    now = settings.now()
    sent = 0
    with sessions() as session:
        profiles = {p.id: p for p in repo.list_profiles(session)}
        for sub in repo.subscriptions(session, channel=repo.EMAIL):
            profile = profiles.get(sub.profile_id)
            if profile is None:
                continue
            items = repo.ranked_tenders(
                session, profile.id, now, min_score=profile.score_threshold, limit=DIGEST_LIMIT
            )
            if not items:
                continue
            try:
                sender.send(digest_email(settings, sub, items, profile))
                sent += 1
            except OSError as exc:
                log.warning("digest to %s failed: %s", sub.target, exc)
    return sent
