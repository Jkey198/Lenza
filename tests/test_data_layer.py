from decimal import Decimal

from tenders.db import repo
from tenders.db.search import UNMARKED, SortKey, TenderQuery, search_tenders
from tenders.db.tables import ScoreRow
from tenders.models import Law, MarkStatus
from tenders.pipeline.prefilter import prefilter
from tenders.pipeline.run import rescore_profile

from .conftest import PROFILES, SAMPLES, make_tender


def numbers(result) -> list[str]:
    return [item.tender.number for item in result.items]


# --- profiles ------------------------------------------------------------------------------


def test_seed_only_into_empty_db(session):
    assert repo.seed_profiles(session, PROFILES) == 4
    session.commit()
    assert repo.seed_profiles(session, PROFILES) == 0
    assert {p.id for p in repo.list_profiles(session)} == {
        "cleaning",
        "events-video",
        "infosec",
        "it-dev",
    }


def test_seed_never_overwrites_site_edits(session):
    repo.seed_profiles(session, PROFILES)
    edited = repo.get_profile(session, "cleaning").model_copy(update={"name": "Edited"})
    repo.save_profile(session, edited)
    session.commit()
    repo.seed_profiles(session, PROFILES, only_if_empty=False)
    assert repo.get_profile(session, "cleaning").name == "Edited"


def test_updated_at_moves_only_on_change(session):
    repo.seed_profiles(session, PROFILES)
    session.commit()
    row = repo.get_profile_row(session, "infosec")
    before = row.updated_at
    repo.save_profile(session, repo.get_profile(session, "infosec"))
    assert row.updated_at == before
    changed = repo.get_profile(session, "infosec").model_copy(update={"score_threshold": 80})
    repo.save_profile(session, changed)
    assert row.updated_at != before


def test_delete_profile_removes_derived_rows(loaded):
    repo.set_mark(loaded, "local:SYN-44-0014", "cleaning", MarkStatus.FAVORITE)
    repo.subscribe(loaded, repo.EMAIL, "a@example.com", "cleaning", confirmed=True)
    loaded.commit()
    repo.delete_profile(loaded, "cleaning")
    loaded.commit()
    assert repo.get_profile(loaded, "cleaning") is None
    assert repo.get_score(loaded, "local:SYN-44-0014", "cleaning") is None
    assert repo.get_mark(loaded, "local:SYN-44-0014", "cleaning") is None
    assert repo.subscriptions(loaded, profile_id="cleaning") == []


def test_rescore_after_edit_touches_only_that_profile(loaded, llm, now):
    other_before = repo.get_score(loaded, "local:SYN-44-0001", "infosec").created_at
    row = repo.get_profile_row(loaded, "cleaning")
    assert not repo.is_rescoring(row)

    edited = repo.get_profile(loaded, "cleaning").model_copy(update={"regions": ["77"]})
    repo.save_profile(loaded, edited)
    loaded.commit()
    assert repo.is_rescoring(row)

    report = rescore_profile(loaded, edited, llm, now, SAMPLES)
    assert not repo.is_rescoring(row)
    assert report.evaluated == 25
    # Moscow-region school cleaning is now out of the regions list
    score = repo.get_score(loaded, "local:SYN-44-0015", "cleaning")
    assert not score.prefilter_passed and "region" in score.prefilter["rejection_codes"]
    assert repo.get_score(loaded, "local:SYN-44-0001", "infosec").created_at == other_before


# --- prefilter codes -----------------------------------------------------------------------


def test_rejection_codes(profile, now):
    result = prefilter(
        make_tender(region_code="66", nmck=Decimal("1"), contract_security_percent=30),
        profile,
        now,
    )
    assert result.rejection_codes == ["region", "nmck_low", "contract_security"]
    assert len(result.rejections) == len(result.rejection_codes)


# --- search: all tenders -------------------------------------------------------------------


def test_search_text_is_case_and_yo_insensitive(loaded, now):
    assert set(numbers(search_tenders(loaded, TenderQuery(q="УБОРКА"), now))) == {
        "SYN-44-0014",
        "SYN-44-0015",
        "SYN-44-0016",
        "SYN-223-0017",
        "SYN-44-0018",
    }
    # "съёмка" with ё in the title, "съемк" in the query
    assert "SYN-44-0021" in numbers(search_tenders(loaded, TenderQuery(q="видеосъемк"), now))
    # several words narrow the result
    assert numbers(search_tenders(loaded, TenderQuery(q="уборка поликлиники"), now)) == [
        "SYN-44-0014"
    ]


def test_search_filters(loaded, now):
    by_law = search_tenders(loaded, TenderQuery(laws=[Law.FZ223], per_page=100), now)
    assert by_law.total == 3 and all(i.tender.law is Law.FZ223 for i in by_law.items)

    by_region = search_tenders(loaded, TenderQuery(regions=["78", "66"], per_page=100), now)
    assert {i.tender.region_code for i in by_region.items} == {"78", "66"}

    by_nmck = search_tenders(
        loaded, TenderQuery(nmck_min=Decimal(1_000_000), nmck_max=Decimal(2_000_000)), now
    )
    assert all(1_000_000 <= i.tender.nmck <= 2_000_000 for i in by_nmck.items)

    by_days = search_tenders(loaded, TenderQuery(min_days_left=14, per_page=100), now)
    assert by_days.total and all(i.tender.days_to_deadline(now) >= 14 for i in by_days.items)


def test_sorting_and_pagination(loaded, now):
    by_deadline = search_tenders(loaded, TenderQuery(sort=SortKey.DEADLINE, per_page=100), now)
    deadlines = [i.tender.deadline_at for i in by_deadline.items]
    assert deadlines == sorted(deadlines)

    by_nmck = search_tenders(loaded, TenderQuery(sort=SortKey.NMCK, per_page=100), now)
    values = [i.tender.nmck for i in by_nmck.items]
    assert values == sorted(values, reverse=True)

    page1 = search_tenders(loaded, TenderQuery(per_page=10, sort=SortKey.DEADLINE), now)
    page3 = search_tenders(loaded, TenderQuery(per_page=10, page=3, sort=SortKey.DEADLINE), now)
    assert page1.total == 25 and page1.pages == 3
    assert len(page1.items) == 10 and len(page3.items) == 5
    assert not set(numbers(page1)) & set(numbers(page3))


# --- search: profile mode ------------------------------------------------------------------


def test_profile_mode_scores_and_rejected(loaded, now):
    result = search_tenders(loaded, TenderQuery(), now, profile_id="infosec")
    assert numbers(result)[0] == "SYN-44-0001"
    assert all(i.score.prefilter_passed for i in result.items)

    with_rejected = search_tenders(
        loaded, TenderQuery(include_rejected=True, per_page=100), now, profile_id="infosec"
    )
    assert with_rejected.total == 25
    # rejected ones go after all scored ones
    passed_flags = [i.score.prefilter_passed for i in with_rejected.items]
    assert passed_flags == sorted(passed_flags, reverse=True)

    fit = search_tenders(loaded, TenderQuery(min_score=70), now, profile_id="infosec")
    assert all(i.score.score >= 70 for i in fit.items) and fit.total == 4


def test_marks_and_status_filter(loaded, now):
    repo.set_mark(loaded, "local:SYN-44-0001", "infosec", MarkStatus.PARTICIPATE, "берём")
    repo.set_mark(loaded, "local:SYN-44-0003", "infosec", MarkStatus.SKIP)
    loaded.commit()

    default = numbers(search_tenders(loaded, TenderQuery(), now, profile_id="infosec"))
    assert "SYN-44-0003" not in default and "SYN-44-0001" in default

    skipped = search_tenders(loaded, TenderQuery(statuses=["skip"]), now, profile_id="infosec")
    assert numbers(skipped) == ["SYN-44-0003"]

    unmarked = numbers(
        search_tenders(loaded, TenderQuery(statuses=[UNMARKED]), now, profile_id="infosec")
    )
    assert "SYN-44-0001" not in unmarked and "SYN-44-0003" not in unmarked

    mark = repo.get_mark(loaded, "local:SYN-44-0001", "infosec")
    assert mark.status == "participate" and mark.note == "берём"
    # clearing status keeps the note; clearing both deletes the mark
    repo.set_mark(loaded, "local:SYN-44-0001", "infosec", None)
    assert repo.get_mark(loaded, "local:SYN-44-0001", "infosec").note == "берём"
    repo.set_mark(loaded, "local:SYN-44-0001", "infosec", None, "")
    assert repo.get_mark(loaded, "local:SYN-44-0001", "infosec") is None


def test_only_new_since_last_visit(loaded, now):
    assert repo.touch_viewed(loaded, "cleaning") is None
    seen_at = repo.touch_viewed(loaded, "cleaning")
    loaded.commit()
    nothing_new = search_tenders(
        loaded, TenderQuery(only_new=True), now, profile_id="cleaning", new_since=seen_at
    )
    assert nothing_new.total == 0

    # a re-scored tender after the visit counts as new
    score = repo.get_score(loaded, "local:SYN-44-0014", "cleaning")
    loaded.query(ScoreRow).filter_by(id=score.id).update({"profile_hash": "stale"})
    loaded.commit()
    rescore_profile(loaded, repo.get_profile(loaded, "cleaning"), _llm(), now, SAMPLES)
    fresh = search_tenders(
        loaded, TenderQuery(only_new=True), now, profile_id="cleaning", new_since=seen_at
    )
    assert numbers(fresh) == ["SYN-44-0014"] and fresh.items[0].is_new


def _llm():
    from tenders.llm.fake import FakeLLM

    return FakeLLM()
