"""LLM provider interface and strict-JSON helper."""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Protocol

from pydantic import BaseModel, ValidationError

log = logging.getLogger(__name__)

MAX_RETRIES = 2


class LLMError(RuntimeError):
    pass


@dataclass
class LLMTask:
    """One request. `context` carries structured data for the fake provider only."""

    kind: str
    system: str
    user: str
    context: dict[str, Any] = field(default_factory=dict)


class LLMProvider(Protocol):
    name: str

    def complete(self, task: LLMTask) -> str:
        """Return raw model text (expected to contain a JSON object)."""
        ...


_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json(text: str) -> Any:
    """Parse JSON from a model reply, tolerating ```json fences and surrounding prose."""
    fenced = _FENCE.search(text)
    candidate = fenced.group(1) if fenced else text
    start, end = candidate.find('{'), candidate.rfind('}')
    if start == -1 or end < start:
        raise ValueError("no JSON object in reply")
    return json.loads(candidate[start : end + 1])


def ask_json[T: BaseModel](provider: LLMProvider, task: LLMTask, model: type[T]) -> T:
    """Call the provider and validate the reply; on bad JSON re-ask with the error attached."""
    current = task
    last_error: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        reply = provider.complete(current)
        try:
            return model.model_validate(extract_json(reply))
        except (ValueError, ValidationError) as exc:
            last_error = exc
            log.warning(
                "%s: invalid JSON from %s (attempt %d): %s",
                task.kind,
                provider.name,
                attempt + 1,
                exc,
            )
            current = LLMTask(
                kind=task.kind,
                system=task.system,
                user=(
                    f"{task.user}\n\nПредыдущий ответ не прошёл проверку: {exc}\n"
                    "Верни только один JSON-объект строго по схеме, без пояснений."
                ),
                context=task.context,
            )
    raise LLMError(f"{task.kind}: no valid JSON after {MAX_RETRIES + 1} attempts: {last_error}")
