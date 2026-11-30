"""Site pages: dashboard, profile selection with filters, all tenders, tender card."""

from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from sqlalchemy.orm import Session

from tenders.db import repo
from tenders.db.search import SearchItem, TenderQuery, open_regions, search_tenders
from tenders.models import NOT_FOUND_TEXT, SUMMARY_FIELDS, CompanyProfile, MarkStatus
from tenders.pipeline.documents import UnsafeDocumentPath, resolve_document
from tenders.web.deps import (
    TEMPLATES,
    SessionDep,
    SettingsDep,
    is_partial,
    parse_query,
    parse_seen,
)

router = APIRouter()

URGENT_DAYS = 3
# before the first visit every match counts as new (same as on the dashboard)
NEVER = datetime(1970, 1, 1, tzinfo=UTC)


@dataclass
class ProfileCard:
    profile: CompanyProfile
    fit: int
    new: int
    urgent: int
    top: list[SearchItem]
    rescoring: bool


def _profile_or_404(session: Session, profile_id: str) -> CompanyProfile:
    profile = repo.get_profile(session, profile_id)
    if profile is None:
        raise HTTPException(404, f"профиль {profile_id} не найден")
    return profile


def _render(request: Request, template: str, partial: str, context: dict) -> Response:
    """Full page normally, only the results fragment for HTMX filter updates."""
    name = partial if is_partial(request) else template
    response = TEMPLATES.TemplateResponse(request, name, context)
    response.headers["Vary"] = "HX-Request"
    return response


@router.get("/", response_class=HTMLResponse)
def dashboard(request: Request, session: SessionDep, settings: SettingsDep):
    # old links: /?profile=x[&rejected=true]
    legacy = request.query_params.get("profile")
    if legacy:
        suffix = "?include_rejected=true" if request.query_params.get("rejected") else ""
        return RedirectResponse(f"/profiles/{legacy}{suffix}", status_code=307)

    now = settings.now()
    cards = []
    for profile in repo.list_profiles(session):
        row = repo.get_profile_row(session, profile.id)
        fit_query = TenderQuery(min_score=profile.score_threshold, per_page=3)
        fit = search_tenders(session, fit_query, now, profile_id=profile.id)
        since = repo.to_utc(row.last_viewed_at) if row.last_viewed_at else None
        new = (
            search_tenders(
                session,
                fit_query.model_copy(update={"only_new": True, "per_page": 1}),
                now,
                profile_id=profile.id,
                new_since=since,
            ).total
            if since
            else fit.total
        )
        urgent = search_tenders(
            session,
            fit_query.model_copy(update={"max_days_left": URGENT_DAYS, "per_page": 1}),
            now,
            profile_id=profile.id,
        ).total
        cards.append(
            ProfileCard(profile, fit.total, new, urgent, fit.items, repo.is_rescoring(row))
        )
    total_open = search_tenders(session, TenderQuery(per_page=1), now).total
    return TEMPLATES.TemplateResponse(
        request, "dashboard.html", {"cards": cards, "total_open": total_open, "now": now}
    )


@router.get("/profiles/{profile_id}", response_class=HTMLResponse)
def profile_tenders(request: Request, profile_id: str, session: SessionDep, settings: SettingsDep):
    profile = _profile_or_404(session, profile_id)
    query, invalid = parse_query(request.query_params)
    if is_partial(request):
        seen = parse_seen(request.query_params.get("seen"))
    else:
        # a full page visit resets "new"; the previous visit time travels in the form
        seen = repo.touch_viewed(session, profile.id) or NEVER
        session.commit()
    now = settings.now()
    result = search_tenders(session, query, now, profile_id=profile.id, new_since=seen)
    return _render(
        request,
        "profile_tenders.html",
        "partials/results.html",
        {
            "profile": profile,
            "profiles": repo.list_profiles(session),
            "profile_id": profile.id,
            "rescoring": repo.is_rescoring(repo.get_profile_row(session, profile.id)),
            "query": query,
            "invalid": invalid,
            "result": result,
            "regions": open_regions(session, now),
            "seen": seen.isoformat() if seen else "",
            "base_url": f"/profiles/{profile.id}",
            "now": now,
        },
    )


@router.get("/tenders", response_class=HTMLResponse)
def all_tenders(request: Request, session: SessionDep, settings: SettingsDep):
    query, invalid = parse_query(request.query_params)
    now = settings.now()
    result = search_tenders(session, query, now)
    return _render(
        request,
        "all_tenders.html",
        "partials/results.html",
        {
            "profile": None,
            "profiles": repo.list_profiles(session),
            "query": query,
            "invalid": invalid,
            "result": result,
            "regions": open_regions(session, now),
            "seen": "",
            "base_url": "/tenders",
            "now": now,
        },
    )


@router.get("/tenders/{tender_id}", response_class=HTMLResponse)
def tender_card(
    request: Request,
    tender_id: str,
    session: SessionDep,
    settings: SettingsDep,
    profile: str | None = None,
):
    tender = repo.get_tender(session, tender_id)
    if tender is None:
        raise HTTPException(404, "закупка не найдена")
    profiles = repo.list_profiles(session)
    current = next((p for p in profiles if p.id == profile), None)
    if profile and current is None:
        raise HTTPException(404, f"профиль {profile} не найден")
    return TEMPLATES.TemplateResponse(
        request,
        "tender.html",
        {
            "tender": tender,
            "profile": current,
            "profiles": profiles,
            "score": repo.get_score(session, tender_id, current.id) if current else None,
            "mark": repo.get_mark(session, tender_id, current.id) if current else None,
            "summary": repo.get_latest_summary(session, tender_id),
            "fields": SUMMARY_FIELDS,
            "not_found": NOT_FOUND_TEXT,
            "now": settings.now(),
        },
    )


@router.get("/tenders/{tender_id}/docs/{index}")
def tender_document(
    tender_id: str, index: int, session: SessionDep, settings: SettingsDep
) -> FileResponse:
    tender = repo.get_tender(session, tender_id)
    if tender is None or not 0 <= index < len(tender.documents):
        raise HTTPException(404, "document not found")
    try:
        path = resolve_document(tender.documents[index], settings.samples_dir)
    except (FileNotFoundError, UnsafeDocumentPath) as exc:
        raise HTTPException(404, "document not available") from exc
    if not path.is_file():
        raise HTTPException(404, "document not available")
    media = "text/plain; charset=utf-8" if path.suffix in {".md", ".txt"} else None
    return FileResponse(path, media_type=media)


@router.post("/tenders/{tender_id}/mark", response_class=HTMLResponse)
def mark_tender(
    request: Request,
    tender_id: str,
    session: SessionDep,
    profile: str,
    status: str = Form(""),
    note: str = Form(""),
):
    """Favorite / participate / skip + note. Empty status clears the decision."""
    current = _profile_or_404(session, profile)
    tender = repo.get_tender(session, tender_id)
    if tender is None:
        raise HTTPException(404, "закупка не найдена")
    try:
        mark_status = MarkStatus(status) if status else None
    except ValueError as exc:
        raise HTTPException(422, f"неизвестный статус: {status}") from exc
    repo.set_mark(session, tender_id, current.id, mark_status, note[:2000])
    session.commit()
    if not is_partial(request):
        return RedirectResponse(f"/tenders/{tender_id}?profile={current.id}", status_code=303)
    return TEMPLATES.TemplateResponse(
        request,
        "partials/mark.html",
        {
            "tender": tender,
            "profile": current,
            "mark": repo.get_mark(session, tender_id, current.id),
            "saved": True,
        },
    )
