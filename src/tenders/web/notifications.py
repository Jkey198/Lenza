"""Notification settings on the site: Telegram deep link and email (double opt-in)."""

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse

from tenders.db import repo
from tenders.notify.emails import normalize_email, request_subscription
from tenders.web.deps import TEMPLATES, SessionDep, SettingsDep

router = APIRouter()


def _page(request: Request, session, settings, profile, *, message="", error="", status=200):
    email_count = len(repo.subscriptions(session, channel=repo.EMAIL, profile_id=profile.id))
    telegram_count = len(repo.subscriptions(session, channel=repo.TELEGRAM, profile_id=profile.id))
    bot = settings.telegram_bot_username.lstrip('@')
    return TEMPLATES.TemplateResponse(
        request,
        "notifications.html",
        {
            "profile": profile,
            "section": "notifications",
            "telegram_link": f"https://t.me/{bot}?start={profile.id}" if bot else None,
            "email_count": email_count,
            "telegram_count": telegram_count,
            "digest_hour": settings.digest_hour,
            "message": message,
            "error": error,
        },
        status_code=status,
    )


@router.get("/profiles/{profile_id}/notifications", response_class=HTMLResponse)
def notifications(request: Request, profile_id: str, session: SessionDep, settings: SettingsDep):
    profile = repo.get_profile(session, profile_id)
    if profile is None:
        raise HTTPException(404, f"профиль {profile_id} не найден")
    return _page(request, session, settings, profile)


@router.post("/profiles/{profile_id}/notifications/email", response_class=HTMLResponse)
def subscribe_email(
    request: Request,
    profile_id: str,
    session: SessionDep,
    settings: SettingsDep,
    email: str = Form(""),
    consent: str = Form(""),
):
    profile = repo.get_profile(session, profile_id)
    if profile is None:
        raise HTTPException(404, f"профиль {profile_id} не найден")
    address = normalize_email(email)
    if address is None:
        return _page(request, session, settings, profile, error="Проверьте адрес почты", status=422)
    if not consent:
        return _page(
            request,
            session,
            settings,
            profile,
            error="Нужно согласие на обработку адреса почты",
            status=422,
        )
    request_subscription(session, settings, request.app.state.email_sender, address, profile)
    session.commit()
    # same answer for new, pending and already confirmed addresses
    return _page(
        request,
        session,
        settings,
        profile,
        message=(
            f"Если адрес {address} ещё не подписан, мы отправили на него письмо "
            "со ссылкой подтверждения."
        ),
    )


@router.get("/subscriptions/confirm/{token}", response_class=HTMLResponse)
def confirm(request: Request, token: str, session: SessionDep):
    sub = repo.confirm_subscription(session, token)
    if sub is None:
        raise HTTPException(404, "ссылка недействительна")
    session.commit()
    profile = repo.get_profile(session, sub.profile_id)
    return TEMPLATES.TemplateResponse(
        request, "subscription.html", {"state": "confirmed", "profile": profile, "token": token}
    )


@router.get("/subscriptions/unsubscribe/{token}", response_class=HTMLResponse)
def unsubscribe_page(request: Request, token: str, session: SessionDep):
    """Confirmation step: mail scanners prefetch links, so the GET itself changes nothing."""
    sub = repo.get_subscription(session, token)
    if sub is None:
        return TEMPLATES.TemplateResponse(request, "subscription.html", {"state": "gone"})
    profile = repo.get_profile(session, sub.profile_id)
    return TEMPLATES.TemplateResponse(
        request, "subscription.html", {"state": "ask", "profile": profile, "token": token}
    )


@router.post("/subscriptions/unsubscribe/{token}", response_class=HTMLResponse)
def unsubscribe(request: Request, token: str, session: SessionDep):
    repo.unsubscribe_by_token(session, token)
    session.commit()
    return TEMPLATES.TemplateResponse(request, "subscription.html", {"state": "gone"})
