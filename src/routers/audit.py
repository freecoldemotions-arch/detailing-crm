"""Страница /audit — журнал событий, только admin."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.core.dependencies import require_admin
from src.core.templating import get_templates, template_ctx
from src.models.user import User
from src.services.audit_service import AuditService

router = APIRouter()


@router.get("/audit")
async def list_audit(
    request: Request,
    page: int = 1,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    items, total = await AuditService(db).list_recent(page=page, per_page=50)
    return get_templates().TemplateResponse(
        "audit/list.html",
        template_ctx(request, user, logs=items, total=total, page=page),
    )
