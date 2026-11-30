import pytest

from tenders.db import repo
from tenders.llm.base import LLMError, LLMTask, ask_json, extract_json
from tenders.models import RelevanceScore
from tenders.pipeline.documents import DocChunk
from tenders.pipeline.scoring import RelevanceScorer, evaluate_tender

from .conftest import make_tender


class ScriptedLLM:
    """Returns prepared replies in order and records the tasks it got."""

    name = "scripted"

    def __init__(self, *replies: str) -> None:
        self.replies = list(replies)
        self.tasks: list[LLMTask] = []

    def complete(self, task: LLMTask) -> str:
        self.tasks.append(task)
        return self.replies.pop(0)


def test_extract_json_from_fenced_reply():
    assert extract_json('Вот ответ:\n```json\n{"score": 80}\n```') == {"score": 80}


def test_ask_json_retries_on_invalid_reply():
    llm = ScriptedLLM(
        "не json", '{"score": 150, "reasons": ["x"]}', '{"score": 81, "reasons": ["ок"]}'
    )
    result = ask_json(llm, LLMTask("score", "sys", "user"), RelevanceScore)
    assert result.score == 81
    assert len(llm.tasks) == 3
    # the retry prompt tells the model what was wrong
    assert "не прошёл проверку" in llm.tasks[1].user


def test_ask_json_gives_up():
    llm = ScriptedLLM("a", "b", "c")
    with pytest.raises(LLMError):
        ask_json(llm, LLMTask("score", "sys", "user"), RelevanceScore)


def test_prompt_contains_tender_and_profile(llm, profile, now):
    from tenders.pipeline.prefilter import prefilter

    tender = make_tender()
    chunk = DocChunk("ТЗ.md", "4. Требования", "Требуется лицензия ФСТЭК.")
    task = RelevanceScorer(llm).build_task(
        tender, profile, prefilter(tender, profile, now), [chunk]
    )
    assert tender.title in task.user and profile.name in task.user
    assert "[ТЗ.md § 4. Требования]" in task.user


def test_fake_penalises_missing_license(llm, profile, now):
    from tenders.pipeline.prefilter import prefilter

    tender = make_tender()
    pre = prefilter(tender, profile, now)
    scorer = RelevanceScorer(llm)
    clean = scorer.score(tender, profile, pre, [])
    licensed = scorer.score(
        tender, profile, pre, [DocChunk("ТЗ.md", "s", "Нужна лицензия ФСБ России на СКЗИ.")]
    )
    assert clean.score >= 70
    assert licensed.score < clean.score - 30
    assert any("ФСБ" in flag for flag in licensed.red_flags)


def test_evaluate_uses_cache(session, profile, now):
    tender = make_tender()
    repo.upsert_tender(session, tender)
    llm = ScriptedLLM('{"score": 77, "reasons": ["подходит"]}')
    scorer = RelevanceScorer(llm)

    row, computed = evaluate_tender(session, tender, profile, now, scorer, lambda t: [])
    assert computed and row.score == 77
    row, computed = evaluate_tender(session, tender, profile, now, scorer, lambda t: [])
    assert not computed and len(llm.tasks) == 1

    # profile change invalidates the cache
    changed = profile.model_copy(update={"keywords": ["разработк", "сайт"]})
    llm.replies.append('{"score": 90, "reasons": ["ещё лучше"]}')
    row, computed = evaluate_tender(session, tender, changed, now, scorer, lambda t: [])
    assert computed and row.score == 90


def test_rejected_tender_does_not_call_llm(session, profile, now):
    tender = make_tender(region_code="66")
    repo.upsert_tender(session, tender)
    llm = ScriptedLLM()
    row, _ = evaluate_tender(session, tender, profile, now, RelevanceScorer(llm), lambda t: [])
    assert not row.prefilter_passed and row.score is None
    assert llm.tasks == []
