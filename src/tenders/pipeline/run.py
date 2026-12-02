"""End-to-end pipeline: fetch -> normalize -> store -> prefilter/score -> summarize -> enqueue."""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from tenders.db import repo
from tenders.llm.base import LLMError, LLMProvider
from tenders.models import CompanyProfile, Tender
from tenders.pipeline.documents import DocChunk, extract_tender_chunks
from tenders.pipeline.normalize import NormalizationError, normalize
from tenders.pipeline.scoring import evaluate_tender
from tenders.pipeline.summarize import Summarizer
from tenders.sources.base import TenderSource

log = logging.getLogger(__name__)


@dataclass
class ProfileReport:
    profile_id: str
    evaluated: int = 0
    passed_prefilter: int = 0
    scored_now: int = 0
    fit: int = 0
    summarized: int = 0
    enqueued: int = 0


@dataclass
class PipelineReport:
    fetched: int = 0
    new: int = 0
    failed: int = 0
    open: int = 0
    profiles: list[ProfileReport] = field(default_factory=list)

    def format(self) -> str:
        lines = [
            f"загружено: {self.fetched}, новых: {self.new}, ошибок нормализации: {self.failed}, "
            f"открытых закупок: {self.open}"
        ]
        for p in self.profiles:
            lines.append(
                f"  [{p.profile_id}] не исключены: {p.passed_prefilter}/{p.evaluated}, "
                f"выше порога: {p.fit}, "
                f"выжимок: {p.summarized}, уведомлений в очереди: {p.enqueued}"
            )
        return "\n".join(lines)


class ChunkCache:
    """Extract each tender's documents once per run, shared by scoring and summaries."""

    def __init__(self, documents_root: Path) -> None:
        self.root = documents_root
        self._cache: dict[str, list[DocChunk]] = {}

    def __call__(self, tender: Tender) -> list[DocChunk]:
        if tender.id not in self._cache:
            self._cache[tender.id] = extract_tender_chunks(tender.documents, self.root)
        return self._cache[tender.id]


def ingest(session: Session, source: TenderSource, report: PipelineReport) -> None:
    for raw in source.fetch_new():
        report.fetched += 1
        try:
            tender = normalize(raw)
        except (NormalizationError, ValueError) as exc:
            report.failed += 1
            log.error("normalize failed: %s", exc)
            continue
        if repo.upsert_tender(session, tender, raw.payload):
            report.new += 1
    session.commit()


def process_profile(
    session: Session,
    profile: CompanyProfile,
    tenders: list[Tender],
    summarizer: Summarizer,
    chunks: ChunkCache,
    now: datetime,
    summary_top_n: int = 10,
) -> ProfileReport:
    """Match open tenders to one profile, summarize the best ones, enqueue notifications."""
    stats = ProfileReport(profile.id)
    for tender in tenders:
        row = evaluate_tender(session, tender, profile, now, chunks)
        stats.evaluated += 1
        stats.passed_prefilter += row.prefilter_passed
        stats.scored_now += 1
    session.commit()

    top = repo.ranked_tenders(
        session, profile.id, now, min_score=profile.score_threshold, limit=summary_top_n
    )
    stats.fit = len(top)
    for item in top:
        if not item.tender.documents:
            continue  # nothing to summarize: requirements come from the platform page
        if repo.get_summary(session, item.tender.id, summarizer.version):
            continue
        try:
            summary = summarizer.summarize(item.tender, chunks(item.tender))
        except LLMError as exc:
            log.error("summary for %s failed: %s", item.tender.id, exc)
            continue
        repo.save_summary(session, item.tender.id, summarizer.version, summary, summarizer.llm.name)
        stats.summarized += 1
    session.commit()

    for item in top:
        for sub in repo.subscriptions(session, profile_id=profile.id):
            # only news since subscribing; older matches are visible on the site
            if item.first_seen and repo.to_utc(item.first_seen) < repo.to_utc(sub.created_at):
                continue
            stats.enqueued += repo.enqueue_notification(
                session, sub.channel, sub.target, item.tender.id, profile.id
            )
    repo.mark_rescored(session, profile.id)
    session.commit()
    return stats


def rescore_profile(
    session: Session,
    profile: CompanyProfile,
    llm: LLMProvider,
    now: datetime,
    documents_root: Path,
    summary_top_n: int = 10,
) -> ProfileReport:
    """Re-evaluate one profile without fetching (after it was edited on the site)."""
    return process_profile(
        session,
        profile,
        repo.open_tenders(session, now),
        Summarizer(llm),
        ChunkCache(documents_root),
        now,
        summary_top_n,
    )


def run_pipeline(
    session: Session,
    source: TenderSource,
    profiles: list[CompanyProfile],
    llm: LLMProvider,
    now: datetime,
    documents_root: Path,
    summary_top_n: int = 10,
) -> PipelineReport:
    report = PipelineReport()
    ingest(session, source, report)

    tenders = repo.open_tenders(session, now)
    report.open = len(tenders)
    summarizer = Summarizer(llm)
    chunks = ChunkCache(documents_root)
    for profile in profiles:
        report.profiles.append(
            process_profile(session, profile, tenders, summarizer, chunks, now, summary_top_n)
        )
    return report
