"""Relevance scoring: prefilter + LLM verdict, cached per (tender, profile, prompt)."""

from dataclasses import asdict
from datetime import datetime

from sqlalchemy.orm import Session

from tenders.db import repo
from tenders.db.tables import ScoreRow
from tenders.llm.base import LLMProvider, LLMTask, ask_json
from tenders.models import CompanyProfile, PrefilterResult, RelevanceScore, Tender
from tenders.pipeline.documents import DocChunk
from tenders.pipeline.prefilter import prefilter
from tenders.profiles import profile_hash
from tenders.prompts import load_prompt
from tenders.text import norm

SCORING_PROMPT = "scoring_v1"
MAX_EXCERPT_CHARS = 6000
# sections that matter for "can we participate at all"
_EXCERPT_MARKERS = ("требован", "лиценз", "допуск", "опыт", "обеспечен", "штраф", "срок", "аванс")


def _money(value) -> str:
    return "не указана" if value is None else f"{value:,.0f} ₽".replace(',', ' ')


def _percent(value: float | None) -> str:
    return "не указано" if value is None else f"{value:g}%"


def doc_excerpt(chunks: list[DocChunk], limit: int = MAX_EXCERPT_CHARS) -> str:
    relevant = [c for c in chunks if any(m in norm(c.text + c.section) for m in _EXCERPT_MARKERS)]
    parts, size = [], 0
    for chunk in relevant or chunks:
        block = f"[{chunk.file} § {chunk.section}]\n{chunk.text}"
        if size + len(block) > limit:
            break
        parts.append(block)
        size += len(block)
    return "\n\n".join(parts) or "документация не загружена"


class RelevanceScorer:
    def __init__(self, llm: LLMProvider, prompt_version: str = SCORING_PROMPT) -> None:
        self.llm = llm
        self.prompt = load_prompt(prompt_version)

    @property
    def version(self) -> str:
        return self.prompt.version

    def build_task(
        self,
        tender: Tender,
        profile: CompanyProfile,
        pre: PrefilterResult,
        chunks: list[DocChunk],
    ) -> LLMTask:
        nmck_range = f"{_money(profile.nmck_min)} — {_money(profile.nmck_max)}"
        system, user = self.prompt.render(
            profile_name=profile.name,
            profile_niche=profile.niche or "не указано",
            profile_description=profile.description,
            capabilities="; ".join(profile.capabilities) or "не указаны",
            nmck_range=nmck_range,
            number=tender.number,
            law=tender.law.value,
            title=tender.title,
            description=tender.description or "—",
            customer=tender.customer,
            region=tender.region_name or tender.region_code or "не указан",
            okpd2=", ".join(tender.okpd2) or "не указаны",
            nmck=_money(tender.nmck),
            deadline=tender.deadline_at.strftime("%d.%m.%Y %H:%M"),
            bid_security=_percent(tender.bid_security_percent),
            contract_security=_percent(tender.contract_security_percent),
            matched_okpd2=", ".join(pre.matched_okpd2) or "нет",
            matched_keywords=", ".join(pre.matched_keywords) or "нет",
            doc_excerpt=doc_excerpt(chunks),
        )
        context = {
            "tender": tender.model_dump(mode="json"),
            "profile": profile.model_dump(mode="json"),
            "prefilter": pre.model_dump(),
            "chunks": [asdict(c) for c in chunks],
        }
        return LLMTask(kind="score", system=system, user=user, context=context)

    def score(
        self,
        tender: Tender,
        profile: CompanyProfile,
        pre: PrefilterResult,
        chunks: list[DocChunk],
    ) -> RelevanceScore:
        return ask_json(self.llm, self.build_task(tender, profile, pre, chunks), RelevanceScore)


def evaluate_tender(
    session: Session,
    tender: Tender,
    profile: CompanyProfile,
    now: datetime,
    scorer: RelevanceScorer,
    load_chunks,
) -> tuple[ScoreRow, bool]:
    """Prefilter and score one tender for one profile. Returns (row, computed_now).

    The LLM is called only for prefilter survivors and only when the cache key
    (profile hash, prompt version) changed.
    """
    p_hash = profile_hash(profile)
    cached = repo.get_score(session, tender.id, profile.id)
    if cached and cached.profile_hash == p_hash and cached.prompt_version == scorer.version:
        return cached, False

    pre = prefilter(tender, profile, now)
    score = None
    if pre.passed:
        score = scorer.score(tender, profile, pre, load_chunks(tender))
    row = repo.save_score(
        session,
        tender_id=tender.id,
        profile_id=profile.id,
        profile_hash=p_hash,
        prompt_version=scorer.version,
        prefilter=pre,
        score=score,
        provider=scorer.llm.name if score else None,
    )
    return row, True
