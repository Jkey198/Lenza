"""Pilot report: minutes from opening a tender analysis to the decision."""

from datetime import timedelta

from tenders.db import repo
from tenders.models import MarkStatus
from tenders.pilot import pilot_report


def test_pilot_report_counts_decisions_and_minutes(loaded):
    session = loaded
    for number, status in (("19187", MarkStatus.PARTICIPATE), ("32616647671", MarkStatus.SKIP)):
        repo.mark_viewed(session, f"local:{number}", "webstudio")
        session.flush()
        mark = repo.set_mark(session, f"local:{number}", "webstudio", status)
        mark.updated_at = mark.viewed_at + timedelta(minutes=12)
    repo.mark_viewed(session, "local:19202", "webstudio")  # opened, not decided yet
    repo.get_participation(session, "local:19187", "webstudio").outcome = "submitted"
    session.commit()

    [stats] = pilot_report(session, "webstudio")
    assert (stats.viewed, stats.decided, stats.participate, stats.skip) == (3, 2, 1, 1)
    assert stats.median_minutes == 12 and stats.submitted == 1
    assert "медиана от открытия до решения: 12.0 мин" in stats.format()


def test_pilot_report_without_activity(loaded):
    [stats] = pilot_report(loaded, "it-dev")
    assert stats.decided == 0 and stats.median_minutes is None
    assert "нет данных" in stats.format()
