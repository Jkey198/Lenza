import json

from tenders.models import NOT_FOUND_TEXT, SUMMARY_FIELDS, SourceRef, SummaryDraft, SummaryItem
from tenders.pipeline.documents import DocChunk, extract_tender_chunks
from tenders.pipeline.normalize import normalize
from tenders.pipeline.summarize import Summarizer, ground
from tenders.sources.local import LocalSamplesSource
from tenders.text import norm

from .conftest import SAMPLES, make_tender

CHUNKS = [
    DocChunk("ТЗ.md", "3. Сроки", "Срок оказания услуг: 45 календарных дней с даты заключения."),
    DocChunk("Контракт.md", "7. Ответственность", "Штраф составляет 1% цены контракта."),
]


def item(field: str, quote: str, file: str = "ТЗ.md", section: str = "3. Сроки") -> SummaryItem:
    return SummaryItem(
        field=field, text="...", quote=quote, source=SourceRef(file=file, section=section)
    )


def test_ground_keeps_verbatim_quotes():
    draft = SummaryDraft(items=[item("terms", "срок оказания услуг: 45 календарных дней")])
    summary = ground(draft, CHUNKS)
    assert len(summary.items) == 1 and summary.dropped_items == 0
    assert "terms" not in summary.missing_fields


def test_ground_drops_invented_quotes():
    draft = SummaryDraft(
        items=[
            item("terms", "Срок оказания услуг: 10 календарных дней"),  # not in the documents
            item(
                "penalties",
                "Штраф составляет 30% цены контракта",
                "Контракт.md",
                "7. Ответственность",
            ),
        ]
    )
    summary = ground(draft, CHUNKS)
    assert summary.items == []
    assert summary.dropped_items == 2
    assert set(summary.missing_fields) == set(SUMMARY_FIELDS)


def test_ground_fixes_wrong_section_reference():
    draft = SummaryDraft(items=[item("penalties", "Штраф составляет 1% цены контракта")])
    summary = ground(draft, CHUNKS)
    assert summary.items[0].source == SourceRef(file="Контракт.md", section="7. Ответственность")


def test_ground_rejects_unknown_fields_and_short_quotes():
    draft = SummaryDraft(items=[item("weather", "Срок оказания услуг"), item("terms", "Срок")])
    assert ground(draft, CHUNKS).dropped_items == 2


class InventingLLM:
    name = "inventing"

    def complete(self, task) -> str:
        return json.dumps(
            {
                "items": [
                    {
                        "field": "bid_security",
                        "text": "5%",
                        "quote": "Обеспечение заявки 5% НМЦК",
                        "source": {"file": "ТЗ.md", "section": "1"},
                    }
                ]
            }
        )


def test_summarizer_never_returns_invented_facts():
    summary = Summarizer(InventingLLM()).summarize(make_tender(), CHUNKS)
    assert summary.items == [] and summary.dropped_items == 1


def test_no_documents_means_everything_missing(llm):
    summary = Summarizer(llm).summarize(make_tender(), [])
    assert summary.missing_fields == list(SUMMARY_FIELDS)
    assert NOT_FOUND_TEXT


def test_fake_summary_on_sample_is_grounded(llm):
    raw = next(
        r for r in LocalSamplesSource(SAMPLES).fetch_new() if r.external_id == "SYN-223-0004"
    )
    tender = normalize(raw)
    chunks = extract_tender_chunks(tender.documents, SAMPLES)
    summary = Summarizer(llm).summarize(tender, chunks)

    fields = {i.field for i in summary.items}
    assert {"terms", "requirements", "bid_security", "contract_security", "penalties"} <= fields
    for summary_item in summary.items:
        source = next(
            c
            for c in chunks
            if c.file == summary_item.source.file and c.section == summary_item.source.section
        )
        assert norm(summary_item.quote) in norm(source.text)


def test_payment_terms_are_summarized_with_a_quote(llm):
    chunk = DocChunk(
        "ТЗ.md",
        "4. Порядок оплаты",
        "Оплата выполненных работ производится в течение 7 рабочих дней "
        "с даты подписания документа о приёмке.",
    )
    summary = Summarizer(llm).summarize(make_tender(), [chunk])
    payment = summary.by_field()["payment"]
    assert payment and payment[0].source.section == "4. Порядок оплаты"
    assert "в течение 7 рабочих дней" in payment[0].quote
