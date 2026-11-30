"""Deterministic offline provider for tests, demos and CI.

It imitates the contract of a real model (JSON reply to a prompt) using simple
rules over the structured `task.context`. Quality is not the point: it lets the
whole pipeline run without API keys and gives eval a reproducible baseline.
"""

import json
import re

from tenders.pipeline.summarize import FIELD_PATTERNS, MAX_ITEMS_PER_FIELD
from tenders.text import norm, split_sentences

# (pattern in documentation, requirement label, capability tokens that cover it)
REQUIREMENTS: list[tuple[re.Pattern[str], str, tuple[str, ...]]] = [
    (re.compile(r"лицензи\w*\s+фстэк"), "лицензия ФСТЭК", ("фстэк",)),
    (re.compile(r"лицензи\w*\s+фсб"), "лицензия ФСБ", ("фсб",)),
    (re.compile(r"государственн\w* тайн"), "допуск к гостайне", ("гостайн",)),
    (re.compile(r"членств\w* в сро|член\w* сро"), "членство в СРО", ("сро",)),
    (re.compile(r"лицензи\w* на медицинск"), "медицинская лицензия", ("медицинск",)),
    (
        re.compile(r"опыт\w* исполнения[^.]{0,80}не менее \d+"),
        "подтверждённый опыт контрактов",
        ("опыт",),
    ),
]

# (pattern, red flag text, penalty)
RISKS: list[tuple[re.Pattern[str], str, int]] = [
    (re.compile(r"аванс\w* не предусмотр|без аванс"), "аванс не предусмотрен", 3),
    (re.compile(r"круглосуточн"), "круглосуточный режим работы", 4),
    (
        re.compile(r"в течение (1|2|3|одного|двух|тр[её]х) \(?\w*\)? ?(рабоч|календарн)"),
        "очень короткие сроки",
        5,
    ),
]
_PENALTY = re.compile(r"штраф[^.]{0,160}?(\d+(?:[.,]\d+)?)\s*(%|процент)")


class FakeLLM:
    name = "fake"

    def complete(self, task) -> str:
        if task.kind == "score":
            return json.dumps(self._score(task.context), ensure_ascii=False)
        if task.kind == "summary":
            return json.dumps(self._summary(task.context), ensure_ascii=False)
        raise ValueError(f"fake LLM: unknown task kind {task.kind}")

    def _score(self, ctx: dict) -> dict:
        profile, pre = ctx["profile"], ctx["prefilter"]
        doc_text = norm(" ".join(chunk["text"] for chunk in ctx.get("chunks", [])))
        capabilities = norm(" ".join(profile.get("capabilities", [])))

        score = 50
        reasons: list[str] = []
        red_flags: list[str] = []

        if pre["matched_okpd2"]:
            score += 15
            reasons.append(f"ОКПД2 {', '.join(pre['matched_okpd2'])} входит в профиль")
        keywords = pre["matched_keywords"]
        if keywords:
            score += min(len(keywords) * 10, 25)
            reasons.append(f"совпали ключевые слова: {', '.join(keywords)}")
        else:
            score -= 10
            red_flags.append("в предмете нет ключевых слов профиля")

        for pattern, label, tokens in REQUIREMENTS:
            if not pattern.search(doc_text):
                continue
            if any(token in capabilities for token in tokens):
                score += 5
                reasons.append(f"требуется {label} — у компании есть")
            else:
                score -= 45
                red_flags.append(f"требуется {label} — в профиле компании нет")

        for pattern, flag, penalty in RISKS:
            if pattern.search(doc_text):
                score -= penalty
                red_flags.append(flag)
        for match in _PENALTY.finditer(doc_text):
            value = float(match.group(1).replace(',', '.'))
            if value >= 10:
                score -= 5
                red_flags.append(f"высокий штраф: {value:g}%")
                break

        if not reasons:
            reasons.append("совпадение с профилем только частичное")
        return {"score": max(0, min(100, score)), "reasons": reasons[:3], "red_flags": red_flags}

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
