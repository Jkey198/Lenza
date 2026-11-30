"""Text helpers shared by filtering and grounding checks."""

import re

_SPACES = re.compile(r"\s+")
_QUOTES = str.maketrans({'«': '"', '»': '"', '“': '"', '”': '"', '„': '"', '–': '-', '—': '-'})


def norm(text: str) -> str:
    """Lowercase, ё→е, unified quotes/dashes, collapsed whitespace."""
    return _SPACES.sub(" ", text.lower().replace('ё', 'е').translate(_QUOTES)).strip()


def contains(haystack: str, needle: str) -> bool:
    return norm(needle) in norm(haystack)


def split_sentences(text: str) -> list[str]:
    """Rough sentence/bullet splitter good enough for procurement documents."""
    parts = re.split(r"(?<=[.!?;])\s+(?=[А-ЯЁA-Z0-9«\"(])|\n+", text)
    result = []
    for part in parts:
        part = part.strip().lstrip("-*•").strip()
        if len(part) >= 15:
            result.append(part)
    return result
