"""Site pages: home, "Подобрано для вашей компании", "Мои площадки", tender analysis."""

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from sqlalchemy.orm import Session

from tenders.db import repo
from tenders.db.search import (
    TenderQuery,
    feed_stats,
    open_categories,
    open_regions,
    platform_counts,
    search_tenders,
)
from tenders.matching import CRITERIA, MatchResult
from tenders.models import NOT_FOUND_TEXT, SUMMARY_FIELDS, CompanyProfile, MarkStatus
from tenders.pipeline.documents import UnsafeDocumentPath, resolve_document
from tenders.platforms import PLATFORMS, recommend
from tenders.pricing import TARIFFS, rubles
from tenders.support import build_plan
from tenders.web.deps import (
    COMPANY_COOKIE,
    TEMPLATES,
    SessionDep,
    SettingsDep,
    is_partial,
    parse_query,
    remember_company,
)

router = APIRouter()

GEO_LABELS = {"moscow": "Москва и область", "regions": "Другие регионы", "remote": "Удалённо"}
STATUS_LABELS = {
    "new": "Новые",
    "viewed": "Просмотренные",
    "favorite": "Сохранённые",
    "participate": "Участвуем",
    "skip": "Не участвуем",
}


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
def home(request: Request, session: SessionDep, settings: SettingsDep):
    # old links: /?profile=x[&rejected=true]
    legacy = request.query_params.get("profile")
    if legacy:
        suffix = "?include_rejected=true" if request.query_params.get("rejected") else ""
        return RedirectResponse(f"/profiles/{legacy}{suffix}", status_code=307)

    now = settings.now()
    companies = repo.list_profiles(session)
    current = next((p for p in companies if p.id == request.cookies.get(COMPANY_COOKIE)), None)
    context: dict = {"companies": companies, "now": now, "section": "home"}
    if current:
        sources = repo.get_sources(session, current.id)
        context.update(
            company=current,
            sources=sources,
            stats=feed_stats(session, current.id, now, sources or None),
            top=search_tenders(
                session,
                TenderQuery(verdicts=["fit"], per_page=3, platforms=sources),
                now,
                profile_id=current.id,
            ).items,
            unseen=search_tenders(
                session,
                TenderQuery(statuses=["new"], per_page=1, platforms=sources),
                now,
                profile_id=current.id,
            ).total,
        )
    context["total_open"] = search_tenders(session, TenderQuery(per_page=1), now).total
    return TEMPLATES.TemplateResponse(request, "home.html", context)


@router.get("/pricing", response_class=HTMLResponse)
def pricing(request: Request):
    """Tariff hypotheses for the pilot: not an offer, the prototype takes no payments."""
    return TEMPLATES.TemplateResponse(
        request, "pricing.html", {"tariffs": TARIFFS, "rubles": rubles, "section": "pricing"}
    )


@router.get("/companies/{profile_id}/select")
def select_company(profile_id: str, session: SessionDep) -> Response:
    """Switch the company this browser works with."""
    _profile_or_404(session, profile_id)
    return remember_company(
        RedirectResponse(f"/profiles/{profile_id}", status_code=303), profile_id
    )


@router.get("/profiles/{profile_id}", response_class=HTMLResponse)
def feed(request: Request, profile_id: str, session: SessionDep, settings: SettingsDep):
    """ "Подобрано для вашей компании": the company's sources, best matches first."""
    profile = _profile_or_404(session, profile_id)
    query, invalid = parse_query(request.query_params)
    sources = repo.get_sources(session, profile.id)
    if not query.platforms and sources:
        query = query.model_copy(update={"platforms": sources})
    if "no" in query.verdicts or query.statuses:
        # an explicit verdict or status filter shows matching tenders whatever the verdict
        query = query.model_copy(update={"include_rejected": True})
    now = settings.now()
    response = _render(
        request,
        "feed.html",
        "partials/feed_results.html",
        {
            "profile": profile,
            "query": query,
            "invalid": invalid,
            "sources": sources,
            "result": search_tenders(session, query, now, profile_id=profile.id),
            "stats": feed_stats(session, profile.id, now, query.platforms or None),
            "categories": open_categories(session, now),
            "rescoring": repo.is_rescoring(repo.get_profile_row(session, profile.id)),
            "profile_id": profile.id,
            "geo_labels": GEO_LABELS,
            "status_labels": STATUS_LABELS,
            "base_url": f"/profiles/{profile.id}",
            "now": now,
            "section": "favorites" if query.statuses == ["favorite"] else "feed",
        },
    )
    return remember_company(response, profile.id)


@router.get("/profiles/{profile_id}/platforms", response_class=HTMLResponse)
def platforms_page(request: Request, profile_id: str, session: SessionDep, settings: SettingsDep):
    """ "Мои площадки": recommended sources of orders with the reasons."""
    profile = _profile_or_404(session, profile_id)
    response = TEMPLATES.TemplateResponse(
        request,
        "platforms.html",
        {
            "profile": profile,
            "recommendations": recommend(profile),
            "sources": repo.get_sources(session, profile.id),
            "counts": platform_counts(session, settings.now()),
            "section": "platforms",
        },
    )
    return remember_company(response, profile.id)


@router.post("/profiles/{profile_id}/sources/{platform_id}", response_class=HTMLResponse)
def toggle_source(
    request: Request,
    profile_id: str,
    platform_id: str,
    session: SessionDep,
    settings: SettingsDep,
    selected: str = Form(""),
):
    """ "Добавить в мои источники" / "Убрать" (HTMX swaps the platform card)."""
    profile = _profile_or_404(session, profile_id)
    if platform_id not in PLATFORMS:
        raise HTTPException(404, "площадка не найдена")
    sources = repo.set_source(session, profile.id, platform_id, selected == "true")
    session.commit()
    if not is_partial(request):
        return RedirectResponse(f"/profiles/{profile.id}/platforms", status_code=303)
    rec = next(r for r in recommend(profile) if r.platform.id == platform_id)
    return TEMPLATES.TemplateResponse(
        request,
        "partials/platform_card.html",
        {
            "profile": profile,
            "rec": rec,
            "sources": sources,
            "counts": platform_counts(session, settings.now()),
            "oob_summary": True,
        },
    )


@router.get("/tenders", response_class=HTMLResponse)
def all_tenders(request: Request, session: SessionDep, settings: SettingsDep):
    query, invalid = parse_query(request.query_params)
    now = settings.now()
    return _render(
        request,
        "all_tenders.html",
        "partials/results.html",
        {
            "profile": None,
            "query": query,
            "invalid": invalid,
            "result": search_tenders(session, query, now),
            "regions": open_regions(session, now),
            "categories": open_categories(session, now),
            "seen": "",
            "base_url": "/tenders",
            "now": now,
            "section": "all",
        },
    )


@router.get("/tenders/{tender_id}", response_class=HTMLResponse)
def tender_analysis(
    request: Request,
    tender_id: str,
    session: SessionDep,
    settings: SettingsDep,
    profile: str | None = None,
):
    """ "Анализ закупки": score by criteria, stop factors, quotes, summary, decision."""
    tender = repo.get_tender(session, tender_id)
    if tender is None:
        raise HTTPException(404, "закупка не найдена")
    profiles = repo.list_profiles(session)
    profile = profile or request.cookies.get(COMPANY_COOKIE)
    current = next((p for p in profiles if p.id == profile), None)
    if request.query_params.get("profile") and current is None:
        raise HTTPException(404, f"профиль {profile} не найден")
    score = repo.get_score(session, tender_id, current.id) if current else None
    plan = None
    if current:
        repo.mark_viewed(session, tender_id, current.id)
        session.commit()
        if score and score.details:
            result = MatchResult.model_validate(score.details)
            plan = build_plan(tender, current, result, settings.now())
    response = TEMPLATES.TemplateResponse(
        request,
        "tender.html",
        {
            "tender": tender,
            "profile": current,
            "profiles": profiles,
            "score": score,
            "details": score.details if score else {},
            "plan": plan,
            "criteria_order": [key for key, _, _ in CRITERIA],
            "mark": repo.get_mark(session, tender_id, current.id) if current else None,
            "summary": repo.get_latest_summary(session, tender_id),
            "fields": SUMMARY_FIELDS,
            "not_found": NOT_FOUND_TEXT,
            "platform": PLATFORMS.get(tender.platform),
            "now": settings.now(),
            "section": "feed" if current else "all",
        },
    )
    return remember_company(response, current.id) if current else response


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
