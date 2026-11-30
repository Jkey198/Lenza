from datetime import datetime
from decimal import Decimal

from tenders.config import MSK
from tenders.pipeline.prefilter import prefilter

from .conftest import make_tender


def test_passes(profile, now):
    result = prefilter(make_tender(), profile, now)
    assert result.passed
    assert result.matched_okpd2 == ["62.01.11"]
    assert result.matched_keywords == ["разработк"]


def test_keyword_alone_is_enough(profile, now):
    result = prefilter(make_tender(okpd2=["84.11"]), profile, now)
    assert result.passed and not result.matched_okpd2


def test_no_category_match(profile, now):
    result = prefilter(make_tender(title="Поставка мебели", okpd2=["31.01"]), profile, now)
    assert not result.passed
    assert "ОКПД2" in result.rejections[0]


def test_stop_words(profile, now):
    result = prefilter(make_tender(title="Разработка и поставка лицензий"), profile, now)
    assert not result.passed
    assert any("стоп-слова" in r for r in result.rejections)


def test_region(profile, now):
    result = prefilter(make_tender(region_code="66", region_name="Свердловская"), profile, now)
    assert not result.passed


def test_nmck_range(profile, now):
    assert not prefilter(make_tender(nmck=Decimal("50000")), profile, now).passed
    assert not prefilter(make_tender(nmck=Decimal("9000000")), profile, now).passed
    unknown = prefilter(make_tender(nmck=None), profile, now)
    assert unknown.passed and unknown.notes == ["НМЦК не указана"]


def test_deadline_too_close(profile, now):
    tender = make_tender(deadline_at=datetime(2026, 11, 30, 9, 0, tzinfo=MSK))
    result = prefilter(tender, profile, now)
    assert not result.passed
    assert "до окончания подачи" in result.rejections[0]


def test_security_limits(profile, now):
    assert not prefilter(make_tender(bid_security_percent=6), profile, now).passed
    assert not prefilter(make_tender(contract_security_percent=30), profile, now).passed


def test_empty_profile_accepts_everything(profile, now):
    open_profile = profile.model_copy(
        update={
            "okpd2": [],
            "keywords": [],
            "stop_words": [],
            "regions": [],
            "nmck_min": None,
            "nmck_max": None,
        }
    )
    assert prefilter(make_tender(title="Что угодно", okpd2=[]), open_profile, now).passed
