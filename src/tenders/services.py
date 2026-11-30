"""Wiring: build pipeline dependencies from settings. Used by CLI, web scheduler and bot."""

import logging
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from tenders.config import Settings
from tenders.db import repo
from tenders.llm.factory import make_llm
from tenders.models import CompanyProfile
from tenders.pipeline.run import PipelineReport, rescore_profile, run_pipeline
from tenders.sources.base import TenderSource
from tenders.sources.local import LocalSamplesSource

log = logging.getLogger(__name__)


def make_source(settings: Settings) -> TenderSource:
    # live adapters (EIS, platforms) plug in here after T1
    return LocalSamplesSource(settings.samples_dir)


def get_profiles(session: Session) -> list[CompanyProfile]:
    return repo.list_profiles(session)


def ensure_seeded(settings: Settings, session_factory: sessionmaker[Session]) -> int:
    """Load YAML demo profiles into an empty DB (site edits are never overwritten)."""
    with session_factory() as session:
        added = repo.seed_profiles(session, settings.profiles_dir)
        session.commit()
    if added:
        log.info("seeded %d profiles from %s", added, settings.profiles_dir)
    return added


def run_once(
    settings: Settings, session_factory: sessionmaker[Session], now: datetime | None = None
) -> PipelineReport:
    ensure_seeded(settings, session_factory)
    with session_factory() as session:
        report = run_pipeline(
            session,
            source=make_source(settings),
            profiles=get_profiles(session),
            llm=make_llm(settings),
            now=now or settings.now(),
            documents_root=settings.samples_dir,
            summary_top_n=settings.summary_top_n,
        )
    log.info("pipeline run:\n%s", report.format())
    return report


def rescore(settings: Settings, session_factory: sessionmaker[Session], profile_id: str) -> None:
    """Background job after a profile edit on the site."""
    with session_factory() as session:
        profile = repo.get_profile(session, profile_id)
        if profile is None:
            return
        rescore_profile(
            session,
            profile,
            make_llm(settings),
            settings.now(),
            settings.samples_dir,
            settings.summary_top_n,
        )
