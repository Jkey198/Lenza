"""Tender source interface. Every data channel (EIS, platforms, local samples) implements it."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol


@dataclass
class RawTender:
    """Notice as received from a source, before normalization."""

    source: str
    external_id: str
    payload: dict[str, Any]
    # document paths inside payload are relative to the source's document root
    documents: list[dict[str, str]] = field(default_factory=list)


class TenderSource(Protocol):
    name: str

    def fetch_new(self, since: datetime | None = None) -> list[RawTender]:
        """Return notices published after `since` (all available when None)."""
        ...
