"""Profile editor: create / edit / delete, live preview, background re-scoring status.

No accounts yet, so profiles are shared (see docs/decisions.md). Add CSRF protection
together with login: until then any visitor can edit any profile anyway.
"""

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from tenders.db import repo
from tenders.db.search import TenderQuery
from tenders.pipeline.run import ChunkCache
from tenders.profile_form import (
    DEFAULT_VALUES,
    ProfileForm,
    parse_profile_form,
    preview,
    profile_to_values,
    slugify,
)
from tenders.services import rescore
from tenders.web.deps import (
    COMPANY_COOKIE,
    TEMPLATES,
    SessionDep,
    SettingsDep,
    parse_query,
    remember_company,
)

router = APIRouter()


def _values_from_filters(query: TenderQuery) -> dict:
    """Prefill a new profile from the "all tenders" filters."""
    values = dict(DEFAULT_VALUES)
    if query.q:
        values["services"] = query.q
    values["regions"] = list(query.regions)
    values["laws"] = [law.value for law in query.laws]
    if query.nmck_min is not None:
        values["nmck_min"] = f"{query.nmck_min:f}"
    if query.nmck_max is not None:
        values["nmck_max"] = f"{query.nmck_max:f}"
    return values


def _editor(request: Request, form: ProfileForm, profile_id: str | None, status: int = 200):
    return TEMPLATES.TemplateResponse(
        request,
        "profile_form.html",
        {"form": form, "profile_id": profile_id, "section": "profile"},
        status_code=status,
    )


@router.get("/profiles/new", response_class=HTMLResponse)
def new_profile(request: Request):
    query, _ = parse_query(request.query_params)
    return _editor(request, ProfileForm(values=_values_from_filters(query)), None)


@router.post("/profiles/new", response_class=HTMLResponse)
async def create_profile(
    request: Request, session: SessionDep, settings: SettingsDep, tasks: BackgroundTasks
):
    taken = {p.id for p in repo.list_profiles(session)}
    form_data = await request.form()
    profile_id = slugify(str(form_data.get("name") or ""), taken)
    form = parse_profile_form(form_data, profile_id)
    if form.profile is None:
        return _editor(request, form, None, status=422)
    repo.save_profile(session, form.profile)
    session.commit()
    tasks.add_task(rescore, settings, request.app.state.sessions, profile_id)
    # onboarding: profile -> recommended platforms -> personal feed
    response = RedirectResponse(f"/profiles/{profile_id}/platforms", status_code=303)
    return remember_company(response, profile_id)


@router.post("/profiles/preview", response_class=HTMLResponse)
async def profile_preview(request: Request, session: SessionDep, settings: SettingsDep):
    form = parse_profile_form(await request.form(), "preview", require_name=False)
    if form.profile is None:
        return TEMPLATES.TemplateResponse(
            request, "partials/preview.html", {"preview": None, "errors": form.errors}
        )
    now = settings.now()
    result = preview(
        form.profile, repo.open_tenders(session, now), now, ChunkCache(settings.samples_dir)
    )
    return TEMPLATES.TemplateResponse(
        request, "partials/preview.html", {"preview": result, "errors": {}, "now": now}
    )


@router.get("/profiles/{profile_id}/edit", response_class=HTMLResponse)
def edit_profile(request: Request, profile_id: str, session: SessionDep):
    profile = repo.get_profile(session, profile_id)
    if profile is None:
        raise HTTPException(404, f"профиль {profile_id} не найден")
    response = _editor(request, ProfileForm(values=profile_to_values(profile)), profile_id)
    return remember_company(response, profile_id)


@router.post("/profiles/{profile_id}/edit", response_class=HTMLResponse)
async def update_profile(
    request: Request,
    profile_id: str,
    session: SessionDep,
    settings: SettingsDep,
    tasks: BackgroundTasks,
):
    row = repo.get_profile_row(session, profile_id)
    if row is None:
        raise HTTPException(404, f"профиль {profile_id} не найден")
    form = parse_profile_form(await request.form(), profile_id)
    if form.profile is None:
        return _editor(request, form, profile_id, status=422)
    before = row.updated_at
    repo.save_profile(session, form.profile)
    session.commit()
    if row.updated_at != before:
        tasks.add_task(rescore, settings, request.app.state.sessions, profile_id)
    return remember_company(
        RedirectResponse(f"/profiles/{profile_id}", status_code=303), profile_id
    )


@router.post("/profiles/{profile_id}/delete")
def delete_profile(profile_id: str, session: SessionDep) -> Response:
    if repo.get_profile_row(session, profile_id) is None:
        raise HTTPException(404, f"профиль {profile_id} не найден")
    repo.delete_profile(session, profile_id)
    session.commit()
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie(COMPANY_COOKIE)
    return response


@router.get("/profiles/{profile_id}/status", response_class=HTMLResponse)
def rescore_status(request: Request, profile_id: str, session: SessionDep):
    """Polled by the selection page while the profile is being re-scored."""
    row = repo.get_profile_row(session, profile_id)
    if row is None:
        raise HTTPException(404, f"профиль {profile_id} не найден")
    return TEMPLATES.TemplateResponse(
        request,
        "partials/rescore_status.html",
        {"profile_id": profile_id, "rescoring": repo.is_rescoring(row), "polled": True},
    )
