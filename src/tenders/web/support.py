"""Screen 5 "Сопровождение": participation plan, readiness check, cover letter, outcome."""

import html

from fastapi import APIRouter, BackgroundTasks, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from tenders.config import Settings
from tenders.db import repo
from tenders.matching import VERDICT_LABELS, MatchResult
from tenders.notify.email import Email
from tenders.platforms import PLATFORMS
from tenders.support import (
    DISCLAIMER,
    OUTCOMES,
    build_plan,
    cover_letter,
    readiness,
)
from tenders.web.deps import (
    COMPANY_COOKIE,
    TEMPLATES,
    SessionDep,
    SettingsDep,
    is_partial,
    remember_company,
)

router = APIRouter()


def _context(
    request: Request, session: Session, settings: Settings, tender_id: str, profile_id: str | None
) -> dict:
    tender = repo.get_tender(session, tender_id)
    if tender is None:
        raise HTTPException(404, "закупка не найдена")
    profile_id = profile_id or request.cookies.get(COMPANY_COOKIE)
    profile = repo.get_profile(session, profile_id) if profile_id else None
    if profile is None:
        raise HTTPException(404, "выберите компанию: сопровождение строится под её профиль")
    score = repo.get_score(session, tender_id, profile.id)
    if score is None or not score.details:
        raise HTTPException(404, "закупка ещё не оценивалась для этой компании")
    now = settings.now()
    result = MatchResult.model_validate(score.details)
    plan = build_plan(tender, profile, result, now)
    progress = repo.get_participation(session, tender_id, profile.id)
    done = set(progress.done or [])
    generated = cover_letter(tender, profile, result, plan)
    return {
        "tender": tender,
        "profile": profile,
        "result": result,
        "plan": plan,
        "done": done,
        "ready": readiness(plan, done),
        "progress": progress,
        "letter": progress.letter if progress.letter is not None else generated,
        "letter_edited": progress.letter is not None,
        "platform": PLATFORMS.get(tender.platform),
        "outcomes": OUTCOMES,
        "disclaimer": DISCLAIMER,
        "now": now,
        "section": "feed",
    }


@router.get("/tenders/{tender_id}/support", response_class=HTMLResponse)
def support_page(
    request: Request,
    tender_id: str,
    session: SessionDep,
    settings: SettingsDep,
    profile: str | None = None,
):
    context = _context(request, session, settings, tender_id, profile)
    session.commit()  # the progress row is created on first visit
    response = TEMPLATES.TemplateResponse(request, "support.html", context)
    return remember_company(response, context["profile"].id)


@router.post("/tenders/{tender_id}/support/items/{item_id}", response_class=HTMLResponse)
def toggle_item(
    request: Request,
    tender_id: str,
    item_id: str,
    session: SessionDep,
    settings: SettingsDep,
    profile: str,
    done: str = Form(""),
):
    context = _context(request, session, settings, tender_id, profile)
    item = next((i for i in context["plan"].items if i.id == item_id), None)
    if item is None:
        raise HTTPException(404, "пункт не найден")
    repo.toggle_plan_item(session, tender_id, context["profile"].id, item_id, done == "true")
    session.commit()
    if not is_partial(request):
        return RedirectResponse(
            f"/tenders/{tender_id}/support?profile={context['profile'].id}", status_code=303
        )
    context = _context(request, session, settings, tender_id, profile)
    return TEMPLATES.TemplateResponse(
        request, "partials/plan_item.html", {**context, "item": item, "oob_readiness": True}
    )


@router.post("/tenders/{tender_id}/support/letter", response_class=HTMLResponse)
def save_letter(
    request: Request,
    tender_id: str,
    session: SessionDep,
    settings: SettingsDep,
    profile: str,
    letter: str = Form(""),
    action: str = Form("save"),
):
    """Save the edited draft, or reset it to the generated one."""
    context = _context(request, session, settings, tender_id, profile)
    progress = context["progress"]
    progress.letter = None if action == "reset" else letter[:20_000]
    session.commit()
    if not is_partial(request):
        return RedirectResponse(
            f"/tenders/{tender_id}/support?profile={context['profile'].id}#letter",
            status_code=303,
        )
    context = _context(request, session, settings, tender_id, profile)
    return TEMPLATES.TemplateResponse(
        request, "partials/letter.html", {**context, "saved": action != "reset"}
    )


@router.post("/tenders/{tender_id}/support/outcome", response_class=HTMLResponse)
def save_outcome(
    request: Request,
    tender_id: str,
    session: SessionDep,
    settings: SettingsDep,
    profile: str,
    outcome: str = Form(""),
    feedback: str = Form(""),
):
    """Step 10: the result of the participation and why."""
    if outcome and outcome not in OUTCOMES:
        raise HTTPException(422, f"неизвестный результат: {outcome}")
    context = _context(request, session, settings, tender_id, profile)
    progress = context["progress"]
    progress.outcome = outcome or None
    progress.feedback = feedback.strip()[:2000]
    session.commit()
    if not is_partial(request):
        return RedirectResponse(
            f"/tenders/{tender_id}/support?profile={context['profile'].id}#outcome",
            status_code=303,
        )
    return TEMPLATES.TemplateResponse(request, "partials/outcome.html", {**context, "saved": True})


@router.post("/tenders/{tender_id}/support/help", response_class=HTMLResponse)
def request_help(
    request: Request,
    tender_id: str,
    background: BackgroundTasks,
    session: SessionDep,
    settings: SettingsDep,
    profile: str,
    contact: str = Form(""),
    comment: str = Form(""),
    consent: str = Form(""),
):
    """Hand the bid over to a person: an email to the team, nothing is stored.

    The prototype has no specialist service; this tests demand for one-off help with a
    specific bid (all three CustDev interviews preferred it to a monthly subscription).
    """
    context = _context(request, session, settings, tender_id, profile)
    contact, comment = contact.strip()[:200], comment.strip()[:2000]
    errors = {}
    if not contact:
        errors["contact"] = "Укажите почту или Telegram, чтобы с вами связались"
    if not consent:
        errors["consent"] = "Нужно согласие на передачу контакта команде"
    if not errors:
        tender, company, result = context["tender"], context["profile"], context["result"]
        lines = [
            f"Компания: {company.name} ({company.id})",
            f"Закупка: {tender.number} — {tender.title}",
            f"Ссылка: {tender.url or 'нет'}",
            f"Вердикт сервиса: {VERDICT_LABELS[result.verdict]}, балл {result.score}",
            f"Готовность: {context['ready'].percent}%",
            f"Контакт: {contact}",
            f"Комментарий: {comment or '—'}",
        ]
        text = "\n".join(lines)
        email = Email(
            to=settings.team_email,
            subject=f"Помощь с заявкой: {tender.number}, {company.name}",
            text=text,
            html="<br>".join(html.escape(line) for line in lines),
        )
        background.add_task(request.app.state.email_sender.send, email)
    context.update(
        help_sent=not errors,
        help_errors=errors,
        help_values={"contact": contact, "comment": comment},
    )
    if not is_partial(request):
        status = 200 if not errors else 422
        return TEMPLATES.TemplateResponse(request, "support.html", context, status_code=status)
    return TEMPLATES.TemplateResponse(request, "partials/help.html", context)
