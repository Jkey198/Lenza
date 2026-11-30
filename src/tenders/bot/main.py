"""Telegram bot (aiogram 3): subscriptions, /top, outbox sender and daily digest.

The pipeline (web process) enqueues notifications in the DB; this process only reads
the outbox and sends, so the bot can restart without losing anything.
"""

import asyncio
import logging
import sys
from html import escape

from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import Message
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.orm import Session, sessionmaker

from tenders.bot.notify import HELP_TEXT, format_digest, format_profiles, format_tender
from tenders.config import Settings, get_settings
from tenders.db import repo
from tenders.db.base import init_db, make_engine, make_session_factory
from tenders.services import ensure_seeded, get_profiles

log = logging.getLogger(__name__)

SEND_INTERVAL_SECONDS = 60
# stay well below Telegram's ~30 msg/s global limit
SEND_PAUSE_SECONDS = 0.1
TOP_LIMIT = 5


def build_router(settings: Settings, sessions: sessionmaker[Session]) -> Router:
    router = Router()

    def profiles_by_id():
        with sessions() as session:
            return {p.id: p for p in get_profiles(session)}

    async def do_subscribe(message: Message, profile_id: str) -> None:
        profiles = profiles_by_id()
        if profile_id not in profiles:
            await message.answer("Укажите id профиля: /subscribe &lt;id&gt;. Список — /profiles")
            return
        with sessions() as session:
            _, created = repo.subscribe(
                session, repo.TELEGRAM, str(message.chat.id), profile_id, confirmed=True
            )
            session.commit()
        text = "Подписка оформлена" if created else "Вы уже подписаны"
        name = escape(profiles[profile_id].name)
        await message.answer(f"{text}: {name}. Текущие лучшие — /top {profile_id}")

    @router.message(CommandStart())
    async def start(message: Message, command: CommandObject) -> None:
        # deep link from the site: t.me/<bot>?start=<profile_id>
        if command.args:
            await do_subscribe(message, command.args.strip())
            return
        await message.answer(HELP_TEXT)

    @router.message(Command("profiles"))
    async def list_profiles(message: Message) -> None:
        with sessions() as session:
            subscribed = {
                s.profile_id
                for s in repo.subscriptions(
                    session, channel=repo.TELEGRAM, target=str(message.chat.id)
                )
            }
            profiles = get_profiles(session)
        await message.answer(format_profiles(profiles, subscribed))

    @router.message(Command("subscribe"))
    async def subscribe(message: Message, command: CommandObject) -> None:
        await do_subscribe(message, (command.args or "").strip())

    @router.message(Command("unsubscribe"))
    async def unsubscribe(message: Message, command: CommandObject) -> None:
        with sessions() as session:
            removed = repo.unsubscribe(
                session,
                repo.TELEGRAM,
                str(message.chat.id),
                (command.args or "").strip() or None,
            )
            session.commit()
        await message.answer(
            f"Отписка выполнена ({removed})." if removed else "Подписок не найдено."
        )

    @router.message(Command("top"))
    async def top(message: Message, command: CommandObject) -> None:
        profiles = profiles_by_id()
        profile_id = (command.args or "").strip()
        with sessions() as session:
            if not profile_id:
                subs = repo.subscriptions(
                    session, channel=repo.TELEGRAM, target=str(message.chat.id)
                )
                profile_id = subs[0].profile_id if subs else ""
            if profile_id not in profiles:
                await message.answer("Укажите профиль: /top &lt;id&gt; (список — /profiles)")
                return
            profile = profiles[profile_id]
            now = settings.now()
            items = repo.ranked_tenders(
                session, profile.id, now, min_score=profile.score_threshold, limit=TOP_LIMIT
            )
        await message.answer(
            format_digest(items, profile, settings.web_base_url, now), disable_web_page_preview=True
        )

    return router


async def send_pending(bot: Bot, settings: Settings, sessions: sessionmaker[Session]) -> int:
    """Deliver queued notifications; returns how many were sent."""
    sent = 0
    with sessions() as session:
        profiles = {p.id: p for p in get_profiles(session)}
        for note in repo.pending_notifications(session, repo.TELEGRAM):
            profile = profiles.get(note.profile_id)
            score = repo.get_score(session, note.tender_id, note.profile_id)
            tender = repo.get_tender(session, note.tender_id)
            if profile and score and tender and score.score is not None:
                item = repo.RankedTender(tender, score)
                text = format_tender(item, profile, settings.web_base_url, settings.now())
                try:
                    await bot.send_message(int(note.target), text, disable_web_page_preview=True)
                    sent += 1
                except TelegramForbiddenError:
                    # user blocked the bot: drop their subscriptions
                    repo.unsubscribe(session, repo.TELEGRAM, note.target)
                except TelegramAPIError as exc:
                    log.warning("send to %s failed, will retry: %s", note.target, exc)
                    continue
                await asyncio.sleep(SEND_PAUSE_SECONDS)
            repo.mark_sent(session, note.id)
            session.commit()
    return sent


async def send_digest(bot: Bot, settings: Settings, sessions: sessionmaker[Session]) -> None:
    now = settings.now()
    with sessions() as session:
        profiles = {p.id: p for p in get_profiles(session)}
        for sub in repo.subscriptions(session, channel=repo.TELEGRAM):
            profile = profiles.get(sub.profile_id)
            if profile is None:
                continue
            items = repo.ranked_tenders(
                session, profile.id, now, min_score=profile.score_threshold, limit=TOP_LIMIT
            )
            try:
                await bot.send_message(
                    int(sub.target),
                    format_digest(items, profile, settings.web_base_url, now),
                    disable_web_page_preview=True,
                )
            except TelegramAPIError as exc:
                log.warning("digest to %s failed: %s", sub.target, exc)
            await asyncio.sleep(SEND_PAUSE_SECONDS)


async def run_bot(settings: Settings) -> None:
    engine = make_engine(settings.database_url)
    if settings.database_url.startswith("sqlite"):
        init_db(engine)
    sessions = make_session_factory(engine)
    ensure_seeded(settings, sessions)
    bot = Bot(settings.telegram_bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dispatcher = Dispatcher()
    dispatcher.include_router(build_router(settings, sessions))

    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.add_job(
        send_pending,
        "interval",
        seconds=SEND_INTERVAL_SECONDS,
        args=[bot, settings, sessions],
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        send_digest,
        "cron",
        hour=settings.digest_hour,
        args=[bot, settings, sessions],
        max_instances=1,
    )
    scheduler.start()
    try:
        await dispatcher.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    settings = get_settings()
    if not settings.telegram_bot_token:
        log.warning("TELEGRAM_BOT_TOKEN is empty: bot is disabled")
        return 0
    asyncio.run(run_bot(settings))
    return 0


if __name__ == "__main__":
    sys.exit(main())
