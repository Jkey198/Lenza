"""Compare scorer verdicts with manual labels (docs/mvp.md: >= 80% agreement)."""

import csv
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from tenders.db import repo
from tenders.db.tables import TenderMarkRow, TenderRow
from tenders.models import CompanyProfile


@dataclass
class Label:
    tender_number: str
    profile_id: str
    fit: bool
    comment: str = ""
    source: str = "local"


@dataclass
class Mismatch:
    label: Label
    score: int | None
    reason: str


@dataclass
class EvalReport:
    total: int = 0
    correct: int = 0
    mismatches: list[Mismatch] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0

    def format(self) -> str:
        lines = [f"совпадение с разметкой: {self.correct}/{self.total} = {self.accuracy:.0%}"]
        for m in self.mismatches:
            expected = "fit" if m.label.fit else "not_fit"
            lines.append(
                f"  ✗ {m.label.tender_number} [{m.label.profile_id}] ожидали {expected}, "
                f"score={m.score}: {m.reason} ({m.label.comment})"
            )
        return "\n".join(lines)


def load_labels(path: Path) -> list[Label]:
    with path.open(encoding="utf-8") as fh:
        return [
            Label(
                row["tender"],
                row["profile"],
                row["label"].strip() == "fit",
                row.get("comment") or "",
                row.get("source") or "local",
            )
            for row in csv.DictReader(fh)
        ]


def evaluate_labels(
    session: Session, labels: list[Label], profiles: list[CompanyProfile]
) -> EvalReport:
    by_id = {p.id: p for p in profiles}
    report = EvalReport()
    for label in labels:
        profile = by_id.get(label.profile_id)
        if profile is None:
            continue
        report.total += 1
        row = repo.get_score(session, f"{label.source}:{label.tender_number}", profile.id)
        predicted = bool(
            row
            and row.prefilter_passed
            and row.score is not None
            and row.score >= profile.score_threshold
        )
        if predicted == label.fit:
            report.correct += 1
            continue
        if row is None:
            reason = "нет оценки (закупка не загружена или срок подачи истёк)"
        elif not row.prefilter_passed:
            reason = "; ".join(row.prefilter.get("rejections", []))
        else:
            reason = "; ".join(row.reasons + row.red_flags)
        report.mismatches.append(Mismatch(label, row.score if row else None, reason))
    return report


# participate/favorite mean "fits us", skip means "does not fit"
_MARK_TO_LABEL = {"participate": "fit", "favorite": "fit", "skip": "not_fit"}


def export_labels(session: Session, path: Path, profile_id: str | None = None) -> int:
    """Write team decisions from the site as labels.csv for `tenders eval` (task T9)."""
    query = (
        select(TenderRow.number, TenderRow.source, TenderMarkRow)
        .join(TenderMarkRow, TenderMarkRow.tender_id == TenderRow.id)
        .where(TenderMarkRow.status.is_not(None))
        .order_by(TenderMarkRow.profile_id, TenderRow.number)
    )
    if profile_id:
        query = query.where(TenderMarkRow.profile_id == profile_id)
    rows = session.execute(query).all()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["tender", "profile", "label", "comment", "source"])
        for number, source, mark in rows:
            writer.writerow(
                [number, mark.profile_id, _MARK_TO_LABEL[mark.status], mark.note, source]
            )
    return len(rows)
