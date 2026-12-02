"""FastAPI app factory: site (Jinja + HTMX), JSON API, pipeline scheduler.

Run: uvicorn tenders.web.app:create_app --factory
"""

import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session, sessionmaker

from tenders.config import Settings, get_settings
from tenders.db.base import init_db, make_engine, make_session_factory
from tenders.notify.email import EmailSender, make_sender
from tenders.notify.emails import send_email_digest, send_pending_emails
from tenders.services import ensure_seeded, run_once
from tenders.web import api, editor, notifications, pages, support
from tenders.web.deps import STATIC_DIR


def create_app(
    settings: Settings | None = None,
    session_factory: sessionmaker[Session] | None = None,
    email_sender: EmailSender | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    _setup_logging()
    email_sender = email_sender or make_sender(settings)
    if session_factory is None:
        engine = make_engine(settings.database_url)
        if settings.database_url.startswith("sqlite"):
            init_db(engine)  # local convenience; Postgres schema comes from alembic
        session_factory = make_session_factory(engine)
    ensure_seeded(settings, session_factory)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        scheduler = None
        if settings.scheduler_enabled:
            from apscheduler.schedulers.background import BackgroundScheduler

            scheduler = BackgroundScheduler(timezone="Europe/Moscow")
            scheduler.add_job(
                run_once,
                "interval",
                args=[settings, session_factory],
                minutes=settings.fetch_interval_minutes,
                next_run_time=datetime.now(),
                max_instances=1,
                coalesce=True,
                id="pipeline",
            )
            # email outbox and digest; Telegram is sent by the bot process
            scheduler.add_job(
                send_pending_emails,
                "interval",
                args=[settings, session_factory, email_sender],
                minutes=1,
                max_instances=1,
                coalesce=True,
                id="email-outbox",
            )
            scheduler.add_job(
                send_email_digest,
                "cron",
                args=[settings, session_factory, email_sender],
                hour=settings.digest_hour,
                id="email-digest",
            )
            scheduler.start()
        yield
        if scheduler:
            scheduler.shutdown(wait=False)

    app = FastAPI(title="Tenders", version="0.2.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.sessions = session_factory
    app.state.email_sender = email_sender
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(api.router)
    # editor first: /profiles/new must win over /profiles/{profile_id}
    app.include_router(editor.router)
    app.include_router(notifications.router)
    app.include_router(support.router)
    app.include_router(pages.router)
    return app


def _setup_logging() -> None:
    """uvicorn configures only its own loggers; without this, pipeline reports and
    console emails (EMAIL_BACKEND=console) never reach the terminal."""
    logger = logging.getLogger("tenders")
    if logger.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
