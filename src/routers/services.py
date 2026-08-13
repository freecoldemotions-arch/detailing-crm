"""Роуты каталога услуг (только admin)."""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.core.dependencies import require_admin
from src.core.forms import opt_decimal, opt_str
from src.core.templating import get_templates, template_ctx
from src.models.user import User
from src.schemas.service import ServiceCreateSchema
from src.services.catalog_service import CatalogService

router = APIRouter()


def _form_to_schema(form: dict) -> ServiceCreateSchema:
    return ServiceCreateSchema(
        name=form.get("name", ""),
        price_from=opt_decimal(form, "price_from") or Decimal(0),
        price_to=opt_decimal(form, "price_to") or Decimal(0),
        duration_hours=opt_decimal(form, "duration_hours"),
        description=opt_str(form, "description"),
    )


@router.get("/services")
async def list_services(
    request: Request,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    services = await CatalogService(db).list_all()
    return get_templates().TemplateResponse(
        "services/list.html", template_ctx(request, user, services=services)
    )


@router.get("/services/new")
async def new_service_form(request: Request, user: User = Depends(require_admin)):
    return get_templates().TemplateResponse(
        "services/form.html",
        template_ctx(request, user, service=None, error=None),
    )


@router.post("/services")
async def create_service(
    request: Request,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    t = get_templates()
    form = dict(await request.form())
    try:
        data = _form_to_schema(form)
    except (ValidationError, ValueError) as exc:
        return t.TemplateResponse(
            "services/form.html",
            template_ctx(request, user, service=None, error=str(exc)),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    svc = await CatalogService(db).create(data)
    return RedirectResponse(
        url=f"/services#s-{svc.id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/services/{service_id}/edit")
async def edit_service_form(
    request: Request,
    service_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    svc = await CatalogService(db).get(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Услуга не найдена")
    return get_templates().TemplateResponse(
        "services/form.html",
        template_ctx(request, user, service=svc, error=None),
    )


@router.post("/services/{service_id}/edit")
async def update_service(
    request: Request,
    service_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    t = get_templates()
    svc = await CatalogService(db).get(service_id)
    if svc is None:
        raise HTTPException(status_code=404, detail="Услуга не найдена")

    form = dict(await request.form())
    try:
        data = _form_to_schema(form)
    except (ValidationError, ValueError) as exc:
        return t.TemplateResponse(
            "services/form.html",
            template_ctx(request, user, service=svc, error=str(exc)),
            status_code=status.HTTP_400_BAD_REQUEST,
        )
    await CatalogService(db).update(service_id, data)
    return RedirectResponse(url="/services", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/services/{service_id}/archive")
async def archive_service(
    service_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    archived = await CatalogService(db).archive(service_id)
    if archived is None:
        raise HTTPException(status_code=404, detail="Услуга не найдена")
    return RedirectResponse(url="/services", status_code=status.HTTP_303_SEE_OTHER)
