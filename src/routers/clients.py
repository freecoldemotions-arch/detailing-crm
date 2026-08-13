"""CRUD клиентов: список, форма создания/редактирования, детали, архивация, live-search."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.audit import audit
from src.core.constants import ROLE_MASTER
from src.core.database import get_session
from src.core.dependencies import get_current_user, master_scope, require_admin
from src.core.forms import checkbox, opt_int, opt_str
from src.core.templating import get_templates, template_ctx
from src.models.user import User
from src.schemas.client import ClientCreateSchema
from src.services.client_service import ClientService, DuplicatePhone

router = APIRouter()


def _form_to_schema(form: dict) -> ClientCreateSchema:
    return ClientCreateSchema(
        full_name=form.get("full_name", ""),
        phone_main=form.get("phone_main", ""),
        phone_extra=opt_str(form, "phone_extra"),
        email=opt_str(form, "email"),
        source=form.get("source", ""),  # type: ignore[arg-type]
        assigned_master_id=opt_int(form, "assigned_master_id"),
        notes=opt_str(form, "notes"),
        consent_personal_data=checkbox(form, "consent_personal_data"),
        consent_date=opt_str(form, "consent_date"),  # type: ignore[arg-type]
        consent_source=opt_str(form, "consent_source"),  # type: ignore[arg-type]
    )


@router.get("/clients")
async def list_clients(
    request: Request,
    q: str = "",
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    svc = ClientService(db)
    master_id = master_scope(user)
    clients = (
        await svc.search(q, master_id=master_id)
        if q
        else await svc.list_active(master_id=master_id)
    )
    t = get_templates()
    if request.headers.get("HX-Request") and request.headers.get("HX-Trigger") in (
        "search",
        "search-input",
    ):
        return t.TemplateResponse(
            "clients/_rows.html", template_ctx(request, user, clients=clients)
        )
    return t.TemplateResponse(
        "clients/list.html", template_ctx(request, user, clients=clients, q=q)
    )


@router.get("/clients/new")
async def new_client_form(request: Request, user: User = Depends(require_admin)):
    return get_templates().TemplateResponse(
        "clients/form.html",
        template_ctx(request, user, client=None, error=None),
    )


@router.post("/clients")
async def create_client(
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
            "clients/form.html",
            template_ctx(request, user, client=None, error=str(exc)),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        client = await ClientService(db).create(data, created_by=user.id)
        await audit(
            db,
            request=request,
            action="create",
            entity_type="client",
            entity_id=client.id,
            user_id=user.id,
        )
    except DuplicatePhone as exc:
        return t.TemplateResponse(
            "clients/form.html",
            template_ctx(
                request,
                user,
                client=None,
                error=f"Клиент с этим телефоном уже есть (id={exc.existing_id})",
            ),
            status_code=status.HTTP_409_CONFLICT,
        )

    return RedirectResponse(
        url=f"/clients/{client.id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/clients/{client_id}")
async def client_detail(
    request: Request,
    client_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    client = await ClientService(db).get(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    if user.role == ROLE_MASTER and client.assigned_master_id != user.id:
        raise HTTPException(status_code=403, detail="Чужой клиент")
    return get_templates().TemplateResponse(
        "clients/detail.html", template_ctx(request, user, client=client)
    )


@router.get("/clients/{client_id}/edit")
async def edit_client_form(
    request: Request,
    client_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    client = await ClientService(db).get(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    return get_templates().TemplateResponse(
        "clients/form.html",
        template_ctx(request, user, client=client, error=None),
    )


@router.post("/clients/{client_id}/edit")
async def update_client(
    request: Request,
    client_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    t = get_templates()
    svc = ClientService(db)
    client = await svc.get(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Клиент не найден")

    form = dict(await request.form())
    try:
        data = _form_to_schema(form)
    except (ValidationError, ValueError) as exc:
        return t.TemplateResponse(
            "clients/form.html",
            template_ctx(request, user, client=client, error=str(exc)),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        await svc.update(client_id, data)
    except DuplicatePhone as exc:
        return t.TemplateResponse(
            "clients/form.html",
            template_ctx(
                request,
                user,
                client=client,
                error=f"Этот телефон уже у клиента id={exc.existing_id}",
            ),
            status_code=status.HTTP_409_CONFLICT,
        )

    return RedirectResponse(
        url=f"/clients/{client_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/clients/{client_id}/archive")
async def archive_client(
    request: Request,
    client_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    archived = await ClientService(db).archive(client_id)
    if archived is None:
        raise HTTPException(status_code=404, detail="Клиент не найден")
    await audit(
        db,
        request=request,
        action="archive",
        entity_type="client",
        entity_id=client_id,
        user_id=user.id,
    )
    return RedirectResponse(url="/clients", status_code=status.HTTP_303_SEE_OTHER)
