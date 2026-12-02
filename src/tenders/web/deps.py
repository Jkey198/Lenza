"""Shared web helpers: templates, DB session, current company, query parsing, HTMX."""

from collections.abc import Iterator
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Annotated
from urllib.parse import urlencode

from fastapi import Depends, Request, Response
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy.orm import Session
from starlette.datastructures import QueryParams

from tenders.config import Settings
from tenders.db import repo
from tenders.db.search import SORT_LABELS, TenderQuery
from tenders.matching import VERDICT_LABELS
from tenders.models import CUSTOMER_TYPES, MARK_LABELS
from tenders.pipeline.prefilter import REJECTION_LABELS
from tenders.platforms import PLATFORMS
from tenders.reference.regions import REGIONS, region_name

WEB_DIR = Path(__file__).parent
STATIC_DIR = WEB_DIR / "static"
# no accounts in the MVP: the browser just remembers which company it works for
COMPANY_COOKIE = "company"

_LIST_FIELDS = {"laws", "regions", "statuses", "verdicts", "platforms", "categories", "geo"}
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


def deadline(value: datetime | None) -> str:
    return "не указан" if value is None else value.strftime("%d.%m.%Y")


def days_left(tender, now: datetime) -> str:
    days = tender.days_to_deadline(now)
    return "срок не указан" if days is None else f"{max(days, 0):.0f} дн."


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


def _current_company(request: Request) -> dict:
    """Context for the navigation: the company this browser works with."""
    company_id = request.cookies.get(COMPANY_COOKIE)
    if not company_id:
        return {"current": None}
    with request.app.state.sessions() as session:
        return {"current": repo.get_profile(session, company_id)}


TEMPLATES = Jinja2Templates(directory=WEB_DIR / "templates", context_processors=[_current_company])
TEMPLATES.env.filters["money"] = money
TEMPLATES.env.filters["dt"] = deadline
TEMPLATES.env.filters["score_class"] = score_class
TEMPLATES.env.filters["region"] = region_name
TEMPLATES.env.globals.update(
    query_url=query_url,
    days_left=days_left,
    MARK_LABELS=MARK_LABELS,
    SORT_LABELS=SORT_LABELS,
    REJECTION_LABELS=REJECTION_LABELS,
    REGIONS=REGIONS,
    PLATFORMS=PLATFORMS,
    VERDICT_LABELS=VERDICT_LABELS,
    CUSTOMER_TYPES=CUSTOMER_TYPES,
)


def remember_company(response: Response, profile_id: str) -> Response:
    response.set_cookie(
        COMPANY_COOKIE, profile_id, max_age=60 * 60 * 24 * 365, httponly=True, samesite="lax"
    )
    return response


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
