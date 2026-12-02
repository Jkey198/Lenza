"""One-page documentation summary with mandatory, verified source quotes."""

import re
from dataclasses import asdict

from tenders.llm.base import LLMProvider, LLMTask, ask_json
from tenders.models import SUMMARY_FIELDS, SourceRef, Summary, SummaryDraft, SummaryItem, Tender
from tenders.pipeline.documents import DocChunk
from tenders.prompts import load_prompt
from tenders.text import norm

SUMMARY_PROMPT = "summary_v2"  # v2: "payment" field (CustDev: deferred payment)
MAX_PROMPT_CHARS = 24000
MAX_ITEMS_PER_FIELD = 2
MIN_QUOTE_CHARS = 10

# cues that a sentence belongs to a field; used to prioritise chunks and by the fake LLM
FIELD_PATTERNS: dict[str, re.Pattern[str]] = {
    "subject": re.compile(
        r"предмет\w* (контракта|закупки|договора)|объ[её]м\w* (услуг|работ|поставки)"
    ),
    "terms": re.compile(r"срок\w* (оказания|выполнения|исполнения|поставки|передачи)"),
    "requirements": re.compile(
        r"лиценз|участник\w* (закупки )?должен|допуск|опыт\w* исполнения|член\w* сро"
    ),
    "bid_security": re.compile(r"обеспечени\w* заявк"),
    "contract_security": re.compile(r"обеспечени\w* исполнения (контракта|договора)"),
    "payment": re.compile(
        r"порядок оплаты|оплат\w*[^.]{0,60}(производ|осуществл|в течение)|предусмотрен\w* аванс"
    ),
    "penalties": re.compile(r"штраф|пен[яи]|неустойк"),
    "pitfalls": re.compile(
        r"аванс\w* не предусмотр|без аванс|круглосуточн|за сч[её]т (исполнителя|подрядчика)"
        r"|выходные и праздничные|отказ\w* от при[её]мки|односторонн"
    ),
}


def format_chunks(chunks: list[DocChunk], limit: int = MAX_PROMPT_CHARS) -> str:
    """Chunks for the prompt, most informative first, within the context budget."""

    def weight(chunk: DocChunk) -> int:
        text = norm(chunk.text)
        return sum(1 for pattern in FIELD_PATTERNS.values() if pattern.search(text))

    ordered = sorted(chunks, key=weight, reverse=True)
    parts, size = [], 0
    for chunk in ordered:
        block = f"### file: {chunk.file} | section: {chunk.section}\n{chunk.text}"
        if size + len(block) > limit:
            continue
        parts.append(block)
        size += len(block)
    return "\n\n".join(parts)


def ground(draft: SummaryDraft, chunks: list[DocChunk]) -> Summary:
    """Keep only items whose quote is literally present in the documents.

    The source reference is re-pointed to the chunk that actually contains the
    quote, so a wrong section label from the model cannot mislead the reader.
    """
    kept: list[SummaryItem] = []
    per_field: dict[str, int] = {}
    seen: set[tuple[str, str]] = set()
    dropped = 0
    for item in draft.items:
        quote = norm(item.quote)
        if item.field not in SUMMARY_FIELDS or len(quote) < MIN_QUOTE_CHARS:
            dropped += 1
            continue
        if (item.field, quote) in seen:
            # the same clause is often repeated across documents
            continue
        chunk = _find_chunk(quote, item.source, chunks)
        if chunk is None:
            dropped += 1
            continue
        if per_field.get(item.field, 0) >= MAX_ITEMS_PER_FIELD:
            continue
        per_field[item.field] = per_field.get(item.field, 0) + 1
        seen.add((item.field, quote))
        kept.append(
            item.model_copy(update={"source": SourceRef(file=chunk.file, section=chunk.section)})
        )
    missing = [field for field in SUMMARY_FIELDS if field not in per_field]
    return Summary(items=kept, missing_fields=missing, dropped_items=dropped)


def _find_chunk(quote: str, ref: SourceRef, chunks: list[DocChunk]) -> DocChunk | None:
    exact = [c for c in chunks if c.file == ref.file and c.section == ref.section]
    same_file = [c for c in chunks if c.file == ref.file]
    for group in (exact, same_file, chunks):
        for chunk in group:
            if quote in norm(chunk.text):
                return chunk
    return None


class Summarizer:
    def __init__(self, llm: LLMProvider, prompt_version: str = SUMMARY_PROMPT) -> None:
        self.llm = llm
        self.prompt = load_prompt(prompt_version)

    @property
    def version(self) -> str:
        return self.prompt.version

    def summarize(self, tender: Tender, chunks: list[DocChunk]) -> Summary:
        if not chunks:
            return Summary(missing_fields=list(SUMMARY_FIELDS))
        system, user = self.prompt.render(
            number=tender.number, title=tender.title, chunks=format_chunks(chunks)
        )
        task = LLMTask(
            kind="summary",
            system=system,
            user=user,
            context={"chunks": [asdict(c) for c in chunks]},
        )
        return ground(ask_json(self.llm, task, SummaryDraft), chunks)
