from datetime import datetime
from decimal import Decimal

import pytest

from tenders.config import MSK
from tenders.models import Law
from tenders.pipeline.normalize import (
    NormalizationError,
    normalize,
    parse_law,
    parse_money,
    parse_okpd2,
    parse_percent,
)
from tenders.sources.base import RawTender
from tenders.sources.local import LocalSamplesSource

from .conftest import SAMPLES


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2 400 000,50", Decimal("2400000.50")),
        ("2\xa0400\xa0000 руб.", Decimal("2400000")),
        ("2,400,000.50", Decimal("2400000.50")),
        (1500, Decimal("1500")),
        ("", None),
        (None, None),
    ],
)
def test_parse_money(raw, expected):
    assert parse_money(raw) == expected


def test_parse_misc():
    assert parse_law("44-ФЗ") is Law.FZ44
    assert parse_law("223") is Law.FZ223
    assert parse_law("коммерческая") is Law.COMMERCIAL
    assert parse_percent("0,5%") == 0.5
    assert parse_percent("") is None
    assert parse_okpd2(["62.01.11.000", {"code": "62.01.11.000"}, "81.21.10"]) == [
        "62.01.11",
        "81.21.10",
    ]


def test_local_source_reads_all_samples():
    raws = LocalSamplesSource(SAMPLES).fetch_new()
    assert len(raws) == 34
    synthetic = [raw for raw in raws if raw.external_id.startswith("SYN")]
    assert len(synthetic) == 25 and all(len(raw.documents) == 3 for raw in synthetic)
    # document paths are relative to the samples root
    assert synthetic[0].documents[0]["path"].count('/') == 2


def test_local_source_since_filter():
    since = datetime(2026, 11, 26, 0, 0, tzinfo=MSK)
    raws = LocalSamplesSource(SAMPLES).fetch_new(since)
    assert raws and len(raws) < 34


def test_normalize_sample():
    raw = next(r for r in LocalSamplesSource(SAMPLES).fetch_new() if r.external_id == "SYN-44-0001")
    tender = normalize(raw)
    assert tender.id == "local:SYN-44-0001"
    assert tender.law is Law.FZ44
    assert tender.nmck == Decimal("2400000.00")
    assert tender.okpd2 == ["62.02.20"]
    assert tender.deadline_at.tzinfo is not None
    assert tender.synthetic


def test_normalize_missing_field():
    with pytest.raises(NormalizationError):
        normalize(RawTender(source="x", external_id="1", payload={"number": "1"}))


def test_normalize_real_tender_without_deadline():
    raw = next(r for r in LocalSamplesSource(SAMPLES).fetch_new() if r.external_id == "32616648858")
    tender = normalize(raw)
    assert tender.deadline_at is None and tender.days_to_deadline(datetime.now(MSK)) is None
    assert tender.platform == "b2b-center" and not tender.synthetic
    assert tender.url.startswith("https://www.b2b-center.ru/")
    assert "requirements_not_loaded" in tender.gaps


def test_real_tenders_keep_their_sources():
    for raw in LocalSamplesSource(SAMPLES).fetch_new():
        tender = normalize(raw)
        if tender.synthetic:
            continue
        # every real tender links to the original page and says when it was taken
        assert tender.url and tender.url.startswith("https://")
        assert "01.12.2026" in tender.source_note
        assert tender.price_text and tender.platform
