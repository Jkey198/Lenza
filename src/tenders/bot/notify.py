"""Telegram message formatting (HTML parse mode). Pure functions, tested without Telegram."""

from datetime import datetime
from html import escape

from tenders.db.repo import RankedTender
from tenders.models import CompanyProfile, Tender


def _money(tender: Tender) -> str:
    if tender.nmck is None:
        return "НМЦК не указана"
    return f"{tender.nmck:,.0f}".replace(',', ' ') + " ₽"


def card_url(base_url: str, tender_id: str, profile_id: str) -> str:
    return f"{base_url.rstrip('/')}/tenders/{tender_id}?profile={profile_id}"


def format_tender(item: RankedTender, profile: CompanyProfile, base_url: str, now: datetime) -> str:
    t, s = item.tender, item.score
    days = t.days_to_deadline(now)
    deadline = (
        "срок не указан" if days is None else f"до {t.deadline_at:%d.%m} ({max(days, 0):.0f} дн.)"
    )
    lines = [
        f"<b>{s.score}/100</b> · {escape(t.title)}",
        f"{escape(t.customer)} · {escape(t.region_name or '—')}",
        f"💰 {_money(t)} · ⏳ подача {deadline} · {t.law.value}",
    ]
    if s.reasons:
        lines.append("✅ " + escape("; ".join(s.reasons[:2])))
    if s.red_flags:
        lines.append("⚠️ " + escape("; ".join(s.red_flags[:3])))
    lines.append(f'<a href="{escape(card_url(base_url, t.id, profile.id))}">Карточка и выжимка</a>')
    return "\n".join(lines)


def format_digest(
    items: list[RankedTender], profile: CompanyProfile, base_url: str, now: datetime
) -> str:
    header = f"<b>Подборка для «{escape(profile.name)}»</b> на {now:%d.%m.%Y}"
    if not items:
        return f"{header}\nСегодня подходящих закупок нет."
    blocks = [format_tender(item, profile, base_url, now) for item in items]
    return header + "\n\n" + "\n\n".join(blocks)


def format_profiles(profiles: list[CompanyProfile], subscribed: set[str]) -> str:
    lines = ["<b>Профили</b> (подписка: /subscribe &lt;id&gt;)"]
    for profile in profiles:
        mark = "🔔" if profile.id in subscribed else "▫️"
        lines.append(
            f"{mark} <code>{escape(profile.id)}</code> — {escape(profile.name)} "
            f"({escape(profile.niche)}, порог {profile.score_threshold})"
        )
    return "\n".join(lines)


HELP_TEXT = (
    "Я присылаю новые закупки, которые подходят профилю вашей компании, "
    "с оценкой 0–100 и выжимкой документации.\n\n"
    "/profiles — список профилей\n"
    "/subscribe &lt;id&gt; — подписаться на профиль\n"
    "/unsubscribe [id] — отписаться\n"
    "/top [id] — лучшие открытые закупки сейчас"
)
