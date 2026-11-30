"""Local samples source (plan B from docs/data-sources.md).

Layout: <root>/<number>/notice.json + <root>/<number>/docs/* . Same interface as live
adapters, so the rest of the pipeline does not care where the data came from.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

from tenders.pipeline.normalize import parse_datetime
from tenders.sources.base import RawTender

log = logging.getLogger(__name__)


class LocalSamplesSource:
    name = "local"

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def fetch_new(self, since: datetime | None = None) -> list[RawTender]:
        if not self.root.is_dir():
            log.warning("samples dir %s does not exist", self.root)
            return []
        result: list[RawTender] = []
        for notice_path in sorted(self.root.glob("*/notice.json")):
            try:
                payload = json.loads(notice_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                log.error("skip broken notice %s: %s", notice_path, exc)
                continue
            if since is not None and parse_datetime(payload["published_at"]) <= since:
                continue
            tender_dir = notice_path.parent
            documents = [
                {
                    "name": doc.get("name") or doc["file"],
                    "path": (tender_dir / doc["file"]).relative_to(self.root).as_posix(),
                }
                for doc in payload.get("documents", [])
                if (tender_dir / doc["file"]).is_file()
            ]
            result.append(
                RawTender(
                    source=self.name,
                    external_id=str(payload["number"]),
                    payload=payload,
                    documents=documents,
                )
            )
        return result
