"""Роуты управления пользователями (admin only)."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.constants import ALL_ROLES
from src.core.database import get_session
from src.core.dependencies import require_admin
from src.core.forms import opt_str
from src.core.templating import get_templates, template_ctx
from src.models.user import User
from src.schemas.user import UserCreateSchema
from src.services.user_service import DuplicateEmail, UserService

router = APIRouter()


@router.get("/users")
async def list_users(
    request: Request,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    users = await UserService(db).list_all()
    return get_templates().TemplateResponse(
        "users/list.html",
        template_ctx(request, user, users=users, roles=ALL_ROLES),
    )


@router.get("/users/new")
async def new_user_form(request: Request, user: User = Depends(require_admin)):
    return get_templates().TemplateResponse(
        "users/form.html",
        template_ctx(request, user, error=None, roles=ALL_ROLES),
    )


@router.post("/users")
async def create_user(
    request: Request,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    t = get_templates()
    form = dict(await request.form())
    try:
        data = UserCreateSchema(
            email=form.get("email", ""),
            full_name=form.get("full_name", ""),
            role=form.get("role", ""),  # type: ignore[arg-type]
            password=form.get("password", ""),
            phone=opt_str(form, "phone"),
        )
    except ValidationError as exc:
        return t.TemplateResponse(
            "users/form.html",
            template_ctx(request, user, error=str(exc), roles=ALL_ROLES),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        await UserService(db).create(data)
    except DuplicateEmail as exc:
        return t.TemplateResponse(
            "users/form.html",
            template_ctx(
                request,
                user,
                error=f"Пользователь с таким email уже есть (id={exc.existing_id})",
                roles=ALL_ROLES,
            ),
            status_code=status.HTTP_409_CONFLICT,
        )

    return RedirectResponse(url="/users", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/users/{user_id}/role")
async def change_role(
    request: Request,
    user_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    form = dict(await request.form())
    role = form.get("role")
    if role not in ALL_ROLES:
        raise HTTPException(status_code=400, detail="invalid role")

    svc = UserService(db)
    target = await svc.get(user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    await svc.set_role(target, role)
    return RedirectResponse(url="/users", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/users/{user_id}/block")
async def toggle_block(
    user_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    """Тоггл блокировки. Безопасность: нельзя заблокировать самого себя."""
    if user_id == user.id:
        raise HTTPException(
            status_code=400, detail="Нельзя заблокировать самого себя"
        )
    svc = UserService(db)
    target = await svc.get(user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    await svc.set_active(target, not target.is_active)
    return RedirectResponse(url="/users", status_code=status.HTTP_303_SEE_OTHER)
