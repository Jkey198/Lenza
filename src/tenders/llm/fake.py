"""Deterministic offline provider for tests, demos and CI.

It imitates the contract of a real model (JSON reply to a prompt) for documentation
summaries: it quotes sentences from the documents that match each summary field.
Quality is not the point: it lets the pipeline run without API keys.
"""

import json

from tenders.pipeline.summarize import FIELD_PATTERNS, MAX_ITEMS_PER_FIELD
from tenders.text import norm, split_sentences


class FakeLLM:
    name = "fake"

    def complete(self, task) -> str:
        if task.kind == "summary":
            return json.dumps(self._summary(task.context), ensure_ascii=False)
        raise ValueError(f"fake LLM: unknown task kind {task.kind}")

    def _summary(self, ctx: dict) -> dict:
        items = []
        for field, pattern in FIELD_PATTERNS.items():
            seen: set[str] = set()
            for chunk in ctx["chunks"]:
                sentences = split_sentences(chunk["text"])
                for index, sentence in enumerate(sentences):
                    if len(seen) >= MAX_ITEMS_PER_FIELD:
                        break
                    if not pattern.search(norm(sentence)) or norm(sentence) in seen:
                        continue
                    seen.add(norm(sentence))
                    quote, text = sentence, sentence
                    if sentence.endswith(':'):
                        # a list follows: quote the whole chunk, summarise the items inline
                        tail = [s.rstrip(";.") for s in sentences[index + 1 :]]
                        quote = chunk["text"].strip()
                        text = f"{sentence} {'; '.join(tail)}"
                    items.append(
                        {
                            "field": field,
                            "text": text if len(text) <= 240 else text[:237] + "...",
                            "quote": quote,
                            "source": {"file": chunk["file"], "section": chunk["section"]},
                        }
                    )
        return {"items": items}
