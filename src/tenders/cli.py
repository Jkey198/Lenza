"""Command line: `tenders init-db | run-once | eval | top | pilot-report`."""

import argparse
import logging
import sys
from datetime import date, datetime
from pathlib import Path

from tenders.config import MSK, get_settings
from tenders.db import repo
from tenders.db.base import init_db, make_engine, make_session_factory
from tenders.evaluation import evaluate_labels, export_labels, load_labels
from tenders.pilot import pilot_report
from tenders.services import get_profiles, run_once


def _now(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.combine(date.fromisoformat(value), datetime.now(MSK).timetz())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="tenders", description="Tender search pipeline")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db", help="create tables (SQLite/local; Postgres uses alembic)")
    run = sub.add_parser("run-once", help="fetch, filter, score, summarize, enqueue")
    run.add_argument("--today", help="override today, YYYY-MM-DD")
    ev = sub.add_parser("eval", help="compare verdicts with manual labels")
    ev.add_argument("--labels", type=Path, default=None)
    ev.add_argument("--today", help="override today, YYYY-MM-DD")
    export = sub.add_parser("export-labels", help="site marks -> labels.csv for eval")
    export.add_argument("--out", type=Path, default=Path("data/labels/site-labels.csv"))
    export.add_argument("--profile", default=None)
    sub.add_parser("seed-profiles", help="import missing YAML profiles into the DB")
    top = sub.add_parser("top", help="print best tenders for a profile")
    top.add_argument("profile")
    top.add_argument("-n", type=int, default=10)
    pilot = sub.add_parser("pilot-report", help="time from opening a tender to the decision")
    pilot.add_argument("--profile", default=None)
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    settings = get_settings()
    engine = make_engine(settings.database_url)
    if settings.database_url.startswith("sqlite"):
        init_db(engine)  # local runs work without a separate init step
    sessions = make_session_factory(engine)

    if args.command == "init-db":
        init_db(engine)
        print(f"tables created in {engine.url.render_as_string(hide_password=True)}")
    elif args.command == "run-once":
        print(run_once(settings, sessions, _now(args.today)).format())
    elif args.command == "eval":
        # make sure every labelled tender has a fresh verdict first
        run_once(settings, sessions, _now(args.today))
        labels = load_labels(args.labels or settings.samples_dir / "labels.csv")
        with sessions() as session:
            report = evaluate_labels(session, labels, get_profiles(session))
        print(report.format())
        return 0 if report.accuracy >= 0.8 else 1
    elif args.command == "export-labels":
        with sessions() as session:
            count = export_labels(session, args.out, args.profile)
        print(f"{count} labels written to {args.out}")
    elif args.command == "seed-profiles":
        with sessions() as session:
            added = repo.seed_profiles(session, settings.profiles_dir, only_if_empty=False)
            session.commit()
        print(f"{added} profiles added from {settings.profiles_dir}")
    elif args.command == "top":
        with sessions() as session:
            for item in repo.ranked_tenders(session, args.profile, settings.now(), limit=args.n):
                print(f"{item.score.score:>3}  {item.tender.number}  {item.tender.title[:90]}")
    elif args.command == "pilot-report":
        with sessions() as session:
            for stats in pilot_report(session, args.profile):
                print(stats.format())
        print(
            "Это время работы на сайте, а не замер экономии: сравните его с оценкой компании, "
            "сколько уходило на закупку без сервиса."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
