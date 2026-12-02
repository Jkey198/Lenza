from tenders.db import repo
from tenders.evaluation import evaluate_labels, load_labels
from tenders.pipeline.run import run_pipeline
from tenders.sources.local import LocalSamplesSource

from .conftest import SAMPLES


def run(session, profiles, llm, now):
    return run_pipeline(
        session, LocalSamplesSource(SAMPLES), profiles, llm, now, documents_root=SAMPLES
    )


def test_end_to_end_on_samples(session, profiles, llm, now):
    report = run(session, profiles, llm, now)
    assert report.fetched == report.new == 35
    assert report.failed == 0

    stats = {p.profile_id: p for p in report.profiles}
    infosec = stats["infosec"]
    assert infosec.passed_prefilter < infosec.evaluated  # unsuitable ones are ruled out
    assert infosec.fit >= 3

    top = repo.ranked_tenders(session, "infosec", now, min_score=70)
    assert all(item.score.score >= 70 for item in top)
    # tenders with documents get a grounded summary; real ones without documents do not
    with_docs = [item for item in top if item.tender.documents]
    assert with_docs and all(repo.get_latest_summary(session, i.tender.id) for i in with_docs)
    assert repo.get_latest_summary(session, "local:19187") is None


def test_second_run_is_idempotent_and_cached(session, profiles, llm, now):
    run(session, profiles, llm, now)
    again = run(session, profiles, llm, now)
    assert again.new == 0
    # summaries (the LLM part) are cached; the rule-based match is simply recomputed
    assert all(p.summarized == 0 for p in again.profiles)


def test_notifications_only_for_subscribers(session, profiles, llm, now):
    repo.subscribe(session, repo.TELEGRAM, "42", "cleaning", confirmed=True)
    repo.subscribe(session, repo.EMAIL, "a@example.com", "cleaning", confirmed=True)
    repo.subscribe(session, repo.EMAIL, "unconfirmed@example.com", "cleaning", confirmed=False)
    session.commit()
    report = run(session, profiles, llm, now)
    cleaning = next(p for p in report.profiles if p.profile_id == "cleaning")
    telegram = repo.pending_notifications(session, repo.TELEGRAM)
    email = repo.pending_notifications(session, repo.EMAIL)
    assert len(telegram) == len(email) == cleaning.fit
    assert cleaning.enqueued == 2 * cleaning.fit
    assert {n.target for n in telegram} == {"42"}
    # unconfirmed email subscriptions get nothing (double opt-in)
    assert {n.target for n in email} == {"a@example.com"}

    # nothing is enqueued twice
    assert run(session, profiles, llm, now).profiles[0].enqueued == 0


def test_eval_on_synthetic_labels(session, profiles, llm, now):
    run(session, profiles, llm, now)
    report = evaluate_labels(session, load_labels(SAMPLES / "labels.csv"), profiles)
    assert report.total >= 20
    assert report.accuracy >= 0.8, report.format()
