"""LLM plumbing used for documentation summaries: strict JSON with retries."""

import pytest
from pydantic import BaseModel, Field

from tenders.llm.base import LLMError, LLMTask, ask_json, extract_json


class Reply(BaseModel):
    score: int = Field(ge=0, le=100)
    reasons: list[str] = Field(min_length=1)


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
    result = ask_json(llm, LLMTask("summary", "sys", "user"), Reply)
    assert result.score == 81
    assert len(llm.tasks) == 3
    # the retry prompt tells the model what was wrong
    assert "не прошёл проверку" in llm.tasks[1].user


def test_ask_json_gives_up():
    llm = ScriptedLLM("a", "b", "c")
    with pytest.raises(LLMError):
        ask_json(llm, LLMTask("summary", "sys", "user"), Reply)


def test_fake_llm_only_summarizes(llm):
    with pytest.raises(ValueError):
        llm.complete(LLMTask("score", "sys", "user"))
