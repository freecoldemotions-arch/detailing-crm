"""Роуты авторизации: GET /login (форма), POST /login (вход), POST /logout."""

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import RedirectResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.core.audit import audit
from src.core.constants import SESSION_COOKIE
from src.core.database import get_session
from src.core.templating import get_templates, template_ctx
from src.services.auth_service import AuthService, InvalidCredentials

router = APIRouter()

# slowapi-Limiter тот же экземпляр должен быть в app.state.limiter (см. main.py).
limiter = Limiter(key_func=get_remote_address)


@router.get("/login")
async def login_page(request: Request):
    return get_templates().TemplateResponse(
        "auth/login.html", template_ctx(request, error=None)
    )


@router.post("/login")
@limiter.limit("5/15minutes")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: AsyncSession = Depends(get_session),
):
    auth = AuthService(db)
    try:
        user = await auth.authenticate(email, password)
    except InvalidCredentials:
        await audit(
            db,
            request=request,
            action="login_failed",
            entity_type="user",
            entity_id=None,
            user_id=None,
            changes={"email": email},
        )
        return get_templates().TemplateResponse(
            "auth/login.html",
            template_ctx(request, error="Неверный email или пароль"),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    sid = await auth.create_session(
        user_id=user.id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await audit(
        db,
        request=request,
        action="login",
        entity_type="user",
        entity_id=user.id,
        user_id=user.id,
    )

    redirect = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    redirect.set_cookie(
        key=SESSION_COOKIE,
        value=sid,
        httponly=True,                      # JS не достанет — защита от XSS
        secure=not settings.debug,          # в проде — только HTTPS
        samesite="lax",                     # защита от CSRF на сторонние GET
        max_age=settings.session_lifetime_days * 86400,
    )
    return redirect


@router.post("/logout")
async def logout(request: Request, db: AsyncSession = Depends(get_session)):
    sid = request.cookies.get(SESSION_COOKIE)
    user_id = None
    if sid:
        # До удаления — узнаём кто это, чтобы залогировать.
        user = await AuthService(db).get_user_by_session(sid)
        user_id = user.id if user else None
        await AuthService(db).delete_session(sid)
    if user_id is not None:
        await audit(
            db,
            request=request,
            action="logout",
            entity_type="user",
            entity_id=user_id,
            user_id=user_id,
        )
    redirect = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    redirect.delete_cookie(SESSION_COOKIE)
    return redirect
