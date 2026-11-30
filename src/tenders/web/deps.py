"""Shared web helpers: templates, DB session dependency, query parsing, HTMX detection."""

from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode

from fastapi import Depends, Request
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session
from starlette.datastructures import QueryParams

from tenders.config import Settings
from tenders.db.search import SORT_LABELS, TenderQuery
from tenders.models import MARK_LABELS
from tenders.pipeline.prefilter import REJECTION_LABELS
from tenders.reference.regions import REGIONS, region_name

WEB_DIR = Path(__file__).parent
TEMPLATES = Jinja2Templates(directory=WEB_DIR / "templates")
STATIC_DIR = WEB_DIR / "static"

_LIST_FIELDS = {"laws", "regions", "statuses"}
_MONEY_FIELDS = {"nmck_min", "nmck_max"}


def money(value: Decimal | None) -> str:
    return "—" if value is None else f"{value:,.0f}".replace(',', ' ') + " ₽"


def score_class(score: int | None) -> str:
    if score is None:
        return "none"
    if score >= 85:
        return "high"
    if score >= 70:
        return "mid"
    return "low"


def query_url(path: str, query: TenderQuery | None = None, **overrides) -> str:
    """Path + query string with non-default filters; overrides with None drop a key."""
    params: dict = query.model_dump(mode="json", exclude_defaults=True) if query else {}
    for key, value in overrides.items():
        if value is None:
            params.pop(key, None)
        else:
            params[key] = value
    params = {k: v for k, v in params.items() if v not in ("", [], None)}
    return f"{path}?{urlencode(params, doseq=True)}" if params else path


TEMPLATES.env.filters["money"] = money
TEMPLATES.env.filters["dt"] = lambda value: value.strftime("%d.%m.%Y")
TEMPLATES.env.filters["score_class"] = score_class
TEMPLATES.env.filters["region"] = region_name
TEMPLATES.env.globals.update(
    query_url=query_url,
    MARK_LABELS=MARK_LABELS,
    SORT_LABELS=SORT_LABELS,
    REJECTION_LABELS=REJECTION_LABELS,
    REGIONS=REGIONS,
)


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.sessions() as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


def is_partial(request: Request) -> bool:
    """HTMX swap request (but not a history restore, which needs the full page)."""
    headers = request.headers
    return (
        headers.get("HX-Request") == "true" and headers.get("HX-History-Restore-Request") != "true"
    )


def parse_query(params: QueryParams) -> tuple[TenderQuery, list[str]]:
    """Build TenderQuery from a GET form: empty inputs are ignored, invalid fields dropped."""
    data: dict = {}
    for key in TenderQuery.model_fields:
        values = [v.strip() for v in params.getlist(key) if v.strip()]
        if not values:
            continue
        if key in _MONEY_FIELDS:
            values = [v.replace(" ", "").replace("\xa0", "").replace(',', '.') for v in values]
        data[key] = values if key in _LIST_FIELDS else values[0]
    try:
        return TenderQuery.model_validate(data), []
    except ValidationError as exc:
        bad = sorted({str(err["loc"][0]) for err in exc.errors()})
        clean = {k: v for k, v in data.items() if k not in bad}
        return TenderQuery.model_validate(clean), bad


def parse_seen(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if value else None
    except ValueError:
        return None
