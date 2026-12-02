from decimal import Decimal

from tenders.db import repo
from tenders.db.search import UNMARKED, SortKey, TenderQuery, search_tenders
from tenders.models import Law, MarkStatus
from tenders.pipeline.prefilter import prefilter
from tenders.pipeline.run import rescore_profile

from .conftest import PROFILES, SAMPLES, make_tender


def numbers(result) -> list[str]:
    return [item.tender.number for item in result.items]


# --- profiles ------------------------------------------------------------------------------


def test_seed_only_into_empty_db(session):
    assert repo.seed_profiles(session, PROFILES) == 5
    session.commit()
    assert repo.seed_profiles(session, PROFILES) == 0
    assert {p.id for p in repo.list_profiles(session)} == {
        "cleaning",
        "events-video",
        "infosec",
        "it-dev",
        "webstudio",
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
    assert report.evaluated == len(repo.open_tenders(loaded, now))
    # Moscow-region school cleaning is now outside the company's regions
    score = repo.get_score(loaded, "local:SYN-44-0015", "cleaning")
    geography = next(c for c in score.details["criteria"] if c["key"] == "geography")
    assert geography["status"] != "ok" and score.verdict != "fit"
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
    assert by_law.total and all(i.tender.law is Law.FZ223 for i in by_law.items)

    by_region = search_tenders(loaded, TenderQuery(regions=["78", "66"], per_page=100), now)
    assert {i.tender.region_code for i in by_region.items} == {"78", "66"}

    by_nmck = search_tenders(
        loaded, TenderQuery(nmck_min=Decimal(1_000_000), nmck_max=Decimal(2_000_000)), now
    )
    assert all(1_000_000 <= i.tender.nmck <= 2_000_000 for i in by_nmck.items)

    by_days = search_tenders(loaded, TenderQuery(min_days_left=14, per_page=100), now)
    assert by_days.total and all(i.tender.days_to_deadline(now) >= 14 for i in by_days.items)

    workspace = search_tenders(loaded, TenderQuery(platforms=["workspace"], per_page=100), now)
    assert workspace.total == 4 and {i.tender.platform for i in workspace.items} == {"workspace"}

    crm = search_tenders(loaded, TenderQuery(categories=["CRM и автоматизация"]), now)
    assert {"19202", "32616648858"} <= set(numbers(crm))
    assert all(i.tender.category == "CRM и автоматизация" for i in crm.items)

    moscow = search_tenders(loaded, TenderQuery(geo=["moscow"], per_page=100), now)
    assert moscow.total and {i.tender.region_code for i in moscow.items} <= {"77", "50"}


def test_sorting_and_pagination(loaded, now):
    by_deadline = search_tenders(loaded, TenderQuery(sort=SortKey.DEADLINE, per_page=100), now)
    deadlines = [i.tender.deadline_at for i in by_deadline.items]
    known = [d for d in deadlines if d is not None]
    # tenders without a stated deadline go last
    assert deadlines == sorted(known) + [None] * (len(deadlines) - len(known))

    by_nmck = search_tenders(loaded, TenderQuery(sort=SortKey.NMCK, per_page=100), now)
    values = [i.tender.nmck for i in by_nmck.items]
    assert values == sorted(values, reverse=True)

    total = len(repo.open_tenders(loaded, now))
    page1 = search_tenders(loaded, TenderQuery(per_page=10, sort=SortKey.DEADLINE), now)
    page3 = search_tenders(loaded, TenderQuery(per_page=10, page=3, sort=SortKey.DEADLINE), now)
    assert page1.total == total and page1.pages == 4
    assert len(page1.items) == 10 and len(page3.items) == 10
    assert not set(numbers(page1)) & set(numbers(page3))


# --- search: profile mode ------------------------------------------------------------------


def test_profile_mode_sorted_by_verdict(loaded, now):
    result = search_tenders(loaded, TenderQuery(per_page=100), now, profile_id="webstudio")
    assert numbers(result)[:2] == ["19187", "19202"]
    # "Не подходит" is hidden unless asked for
    assert all(i.score.verdict != "no" for i in result.items)

    everything = search_tenders(
        loaded, TenderQuery(include_rejected=True, per_page=100), now, profile_id="webstudio"
    )
    assert everything.total == len(repo.open_tenders(loaded, now))
    rank = {"fit": 0, "check": 1, "no": 2}
    verdicts = [rank[i.score.verdict] for i in everything.items]
    assert verdicts == sorted(verdicts)

    fit = search_tenders(loaded, TenderQuery(verdicts=["fit"]), now, profile_id="webstudio")
    assert set(numbers(fit)) == {"19187", "19202"}


def test_marks_and_status_filter(loaded, now):
    repo.set_mark(loaded, "local:SYN-44-0001", "infosec", MarkStatus.PARTICIPATE, "берём")
    repo.set_mark(loaded, "local:SYN-44-0003", "infosec", MarkStatus.SKIP)
    loaded.commit()

    everything = TenderQuery(include_rejected=True, per_page=100)
    default = numbers(search_tenders(loaded, everything, now, profile_id="infosec"))
    assert "SYN-44-0003" not in default and "SYN-44-0001" in default

    skipped = search_tenders(
        loaded, TenderQuery(statuses=["skip"], include_rejected=True), now, profile_id="infosec"
    )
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


def test_new_and_viewed(loaded, now):
    query = TenderQuery(statuses=["new"], per_page=100)
    before = search_tenders(loaded, query, now, profile_id="webstudio")
    assert before.total and all(i.is_new for i in before.items)

    repo.mark_viewed(loaded, "local:19187", "webstudio")
    loaded.commit()
    after = search_tenders(loaded, query, now, profile_id="webstudio")
    assert after.total == before.total - 1 and "19187" not in numbers(after)
    viewed = search_tenders(loaded, TenderQuery(statuses=["viewed"]), now, profile_id="webstudio")
    assert numbers(viewed) == ["19187"]

    # a view alone keeps the mark row; clearing a decision does not forget the view
    repo.set_mark(loaded, "local:19187", "webstudio", MarkStatus.FAVORITE)
    repo.set_mark(loaded, "local:19187", "webstudio", None, "")
    assert repo.get_mark(loaded, "local:19187", "webstudio").viewed_at is not None


def test_outdated_local_db_gives_a_clear_error(tmp_path):
    import sqlite3

    import pytest

    from tenders.db.base import SchemaOutdated, init_db, make_engine

    db = tmp_path / "old.db"
    with sqlite3.connect(db) as con:
        con.execute("create table profiles (id varchar primary key, data json)")
    with pytest.raises(SchemaOutdated, match=r"profiles\.sources"):
        init_db(make_engine(f"sqlite:///{db}"))
