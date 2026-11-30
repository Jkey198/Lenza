"""JSON API and healthcheck."""

import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from tenders.db import repo
from tenders.db.search import search_tenders
from tenders.web.deps import SessionDep, SettingsDep, parse_query

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
def health(session: SessionDep) -> JSONResponse:
    try:
        session.execute(text("SELECT 1"))
    except Exception as exc:  # report any DB failure as unhealthy
        log.error("healthcheck failed: %s", exc)
        return JSONResponse({"status": "error", "db": "unavailable"}, status_code=503)
    return JSONResponse({"status": "ok", "db": "ok"})


@router.get("/api/tenders")
def api_tenders(
    request: Request, session: SessionDep, settings: SettingsDep, profile: str | None = None
) -> JSONResponse:
    """Same filters as the site. Total count is in the X-Total-Count header."""
    if profile and repo.get_profile(session, profile) is None:
        raise HTTPException(404, f"profile {profile} not found")
    query, invalid = parse_query(request.query_params)
    if invalid:
        raise HTTPException(422, f"invalid filters: {', '.join(invalid)}")
    result = search_tenders(session, query, settings.now(), profile_id=profile)
    items = [
        {
            "tender": item.tender.model_dump(mode="json"),
            "profile": profile,
            "prefilter": item.score.prefilter if item.score else None,
            "score": item.score.score if item.score else None,
            "reasons": item.score.reasons if item.score else [],
            "red_flags": item.score.red_flags if item.score else [],
            "mark": item.mark.status if item.mark else None,
        }
        for item in result.items
    ]
    return JSONResponse(items, headers={"X-Total-Count": str(result.total)})
