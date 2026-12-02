"""Pilot report: how fast a company decides on tenders with the service.

The main pilot question (CustDev, 2026-12-02) is how much time the service saves on
procurement. The site can only measure its own part: minutes from the first opening
of a tender analysis to the decision "участвуем / не участвуем". Time saved is this
compared with the company's own estimate without the service (interviews: 30-60
minutes per tender just to read the documents) - collect that estimate in person.
"""

from dataclasses import dataclass
from datetime import datetime
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session

from tenders.db.tables import ParticipationRow, ProfileRow, TenderMarkRow
from tenders.models import MarkStatus

DECISIONS = {MarkStatus.PARTICIPATE.value, MarkStatus.SKIP.value}
SUBMITTED = {"submitted", "won", "lost"}


@dataclass
class PilotStats:
    profile_id: str
    viewed: int  # analyses opened
    decided: int  # "участвуем" or "не участвуем"
    participate: int
    skip: int
    minutes_to_decision: list[float]
    submitted: int  # outcome recorded on the support page

    @property
    def median_minutes(self) -> float | None:
        return median(self.minutes_to_decision) if self.minutes_to_decision else None

    def format(self) -> str:
        med = self.median_minutes
        return (
            f"[{self.profile_id}] открыто разборов: {self.viewed}, решений: {self.decided} "
            f"(участвуем {self.participate}, не участвуем {self.skip}), "
            f"медиана от открытия до решения: "
            f"{'нет данных' if med is None else f'{med:.1f} мин'}, "
            f"заявок с результатом: {self.submitted}"
        )


def _minutes(start: datetime, end: datetime) -> float | None:
    if start.tzinfo is None or end.tzinfo is None:  # SQLite returns naive values
        start, end = start.replace(tzinfo=None), end.replace(tzinfo=None)
    seconds = (end - start).total_seconds()
    return seconds / 60 if seconds >= 0 else None


def pilot_report(session: Session, profile_id: str | None = None) -> list[PilotStats]:
    ids = [profile_id] if profile_id else list(session.scalars(select(ProfileRow.id)))
    report = []
    for pid in sorted(ids):
        marks = session.scalars(select(TenderMarkRow).where(TenderMarkRow.profile_id == pid))
        stats = PilotStats(pid, 0, 0, 0, 0, [], 0)
        for mark in marks:
            if mark.viewed_at:
                stats.viewed += 1
            if mark.status not in DECISIONS:
                continue
            stats.decided += 1
            if mark.status == MarkStatus.PARTICIPATE.value:
                stats.participate += 1
            else:
                stats.skip += 1
            if mark.viewed_at:
                minutes = _minutes(mark.viewed_at, mark.updated_at)
                if minutes is not None:
                    stats.minutes_to_decision.append(minutes)
        stats.submitted = len(
            session.scalars(
                select(ParticipationRow.id).where(
                    ParticipationRow.profile_id == pid, ParticipationRow.outcome.in_(SUBMITTED)
                )
            ).all()
        )
        report.append(stats)
    return report
