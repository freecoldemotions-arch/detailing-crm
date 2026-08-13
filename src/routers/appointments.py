"""Роуты appointments — список, форма, статусные переходы, календарь."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.audit import audit
from src.core.constants import ROLE_ADMIN, ROLE_MASTER
from src.core.database import get_session
from src.core.dependencies import (
    get_current_user,
    master_scope,
    require_admin,
    require_master_or_admin,
)
from src.core.forms import opt_decimal, opt_int, opt_str
from src.core.templating import get_templates, template_ctx
from src.models.car import Car
from src.models.client import Client
from src.models.service import Service
from src.models.user import User
from src.schemas.appointment import (
    AppointmentCancelSchema,
    AppointmentCompleteSchema,
    AppointmentCreateSchema,
    AppointmentRescheduleSchema,
)
from src.services.appointment_service import (
    AppointmentForbidden,
    AppointmentNotFound,
    AppointmentService,
    IllegalStatusTransition,
    SlotConflict,
)
from src.services.import_service import ImportService

router = APIRouter()


def _is_admin(user: User) -> bool:
    return user.role == ROLE_ADMIN


def _parse_iso(form: dict, key: str) -> datetime:
    raw = form.get(key, "")
    if not raw:
        raise ValueError(f"missing {key}")
    # HTML datetime-local не присылает таймзону — трактуем как UTC.
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"invalid datetime {key}={raw!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _create_form_to_schema(form: dict) -> AppointmentCreateSchema:
    return AppointmentCreateSchema(
        client_id=opt_int(form, "client_id") or 0,
        car_id=opt_int(form, "car_id") or 0,
        service_id=opt_int(form, "service_id") or 0,
        master_id=opt_int(form, "master_id") or 0,
        start_datetime=_parse_iso(form, "start_datetime"),
        end_datetime=_parse_iso(form, "end_datetime"),
        notes=opt_str(form, "notes"),
        time_is_approximate=form.get("time_is_approximate") in ("true", "on", "1"),
    )


# ---- list ----


@router.get("/appointments")
async def list_appointments(
    request: Request,
    status_filter: str | None = None,
    master_filter: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    page: int = 1,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    statuses = [s for s in (status_filter or "").split(",") if s] or None
    df = datetime.fromisoformat(date_from) if date_from else None
    dt = datetime.fromisoformat(date_to) if date_to else None
    if df and df.tzinfo is None:
        df = df.replace(tzinfo=timezone.utc)
    if dt and dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    # Master видит только свои записи; admin может фильтровать по мастеру.
    if user.role == ROLE_MASTER:
        effective_master = user.id
    else:
        effective_master = master_filter

    items, total = await AppointmentService(db).list_filtered(
        master_id=effective_master,
        statuses=statuses,
        date_from=df,
        date_to=dt,
        page=page,
        per_page=50,
    )

    today = datetime.now(timezone.utc).date()
    tomorrow = today + timedelta(days=1)
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=7)

    return get_templates().TemplateResponse(
        "appointments/list.html",
        template_ctx(
            request,
            user,
            appointments=items,
            total=total,
            page=page,
            status_filter=status_filter or "",
            master_filter=master_filter,
            date_from=date_from or "",
            date_to=date_to or "",
            today=today.isoformat(),
            tomorrow=tomorrow.isoformat(),
            week_start=week_start.isoformat(),
            week_end=week_end.isoformat(),
        ),
    )


# ---- new / create ----


async def _ref_data_for_form(db: AsyncSession, user: User) -> dict:
    """Списки клиентов/услуг/мастеров для select-ов в форме."""
    clients_q = select(Client).where(Client.is_active.is_(True)).order_by(
        Client.full_name
    )
    if user.role == ROLE_MASTER:
        clients_q = clients_q.where(Client.assigned_master_id == user.id)
    clients = list((await db.execute(clients_q)).scalars())

    services = list(
        (
            await db.execute(
                select(Service).where(Service.is_active.is_(True)).order_by(Service.name)
            )
        ).scalars()
    )
    masters = list(
        (
            await db.execute(
                select(User)
                .where(User.role == ROLE_MASTER, User.is_active.is_(True))
                .order_by(User.full_name)
            )
        ).scalars()
    )
    return {"clients": clients, "services": services, "masters": masters}


@router.get("/appointments/new")
async def new_appointment_form(
    request: Request,
    user: User = Depends(require_master_or_admin),
    db: AsyncSession = Depends(get_session),
):
    refs = await _ref_data_for_form(db, user)
    return get_templates().TemplateResponse(
        "appointments/form.html",
        template_ctx(request, user, appt=None, error=None, **refs),
    )


@router.get("/appointments/cars")
async def cars_for_client(
    request: Request,
    client_id: int,
    user: User = Depends(require_master_or_admin),
    db: AsyncSession = Depends(get_session),
):
    """HTMX-эндпоинт: при выборе клиента в форме подгружает его машины."""
    cars = list(
        (
            await db.execute(
                select(Car).where(Car.client_id == client_id).order_by(Car.id)
            )
        ).scalars()
    )
    return get_templates().TemplateResponse(
        "appointments/_car_options.html",
        template_ctx(request, user, cars=cars),
    )


@router.post("/appointments")
async def create_appointment(
    request: Request,
    user: User = Depends(require_master_or_admin),
    db: AsyncSession = Depends(get_session),
):
    t = get_templates()
    form = dict(await request.form())
    try:
        data = _create_form_to_schema(form)
    except (ValidationError, ValueError) as exc:
        refs = await _ref_data_for_form(db, user)
        return t.TemplateResponse(
            "appointments/form.html",
            template_ctx(request, user, appt=None, error=str(exc), **refs),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    try:
        appt = await AppointmentService(db).create(data, created_by=user.id)
        await audit(
            db, request=request, action="create",
            entity_type="appointment", entity_id=appt.id, user_id=user.id,
        )
    except SlotConflict as exc:
        refs = await _ref_data_for_form(db, user)
        return t.TemplateResponse(
            "appointments/form.html",
            template_ctx(
                request,
                user,
                appt=None,
                error=f"Мастер занят с {exc.start:%d.%m %H:%M} до {exc.end:%H:%M}",
                **refs,
            ),
            status_code=status.HTTP_409_CONFLICT,
        )

    return RedirectResponse(
        url=f"/appointments/{appt.id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/appointments/{appt_id}")
async def appointment_detail(
    request: Request,
    appt_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    appt = await AppointmentService(db).get(appt_id)
    if appt is None:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    if user.role == ROLE_MASTER and appt.master_id != user.id:
        raise HTTPException(status_code=403, detail="Чужая запись")
    return get_templates().TemplateResponse(
        "appointments/detail.html",
        template_ctx(request, user, appt=appt),
    )


# ---- transitions ----


def _map_lifecycle_error(exc: Exception) -> HTTPException:
    if isinstance(exc, AppointmentNotFound):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, AppointmentForbidden):
        return HTTPException(status_code=403, detail="Не ваша запись")
    if isinstance(exc, IllegalStatusTransition):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, SlotConflict):
        return HTTPException(
            status_code=409,
            detail=f"Мастер занят с {exc.start:%d.%m %H:%M} до {exc.end:%H:%M}",
        )
    raise exc


@router.post("/appointments/{appt_id}/start")
async def start_appointment(
    request: Request,
    appt_id: int,
    user: User = Depends(require_master_or_admin),
    db: AsyncSession = Depends(get_session),
):
    try:
        await AppointmentService(db).start(appt_id, user.id, _is_admin(user))
    except (
        AppointmentNotFound,
        AppointmentForbidden,
        IllegalStatusTransition,
    ) as exc:
        raise _map_lifecycle_error(exc)
    await audit(
        db, request=request, action="start",
        entity_type="appointment", entity_id=appt_id, user_id=user.id,
    )
    return RedirectResponse(
        url=f"/appointments/{appt_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/appointments/{appt_id}/complete")
async def complete_appointment(
    request: Request,
    appt_id: int,
    user: User = Depends(require_master_or_admin),
    db: AsyncSession = Depends(get_session),
):
    form = dict(await request.form())
    price = opt_decimal(form, "actual_price")
    if price is None:
        raise HTTPException(status_code=400, detail="Цена обязательна")

    try:
        await AppointmentService(db).complete(
            appt_id,
            AppointmentCompleteSchema(
                actual_price=price, notes=opt_str(form, "notes")
            ),
            user.id,
            _is_admin(user),
        )
    except (
        AppointmentNotFound,
        AppointmentForbidden,
        IllegalStatusTransition,
    ) as exc:
        raise _map_lifecycle_error(exc)
    await audit(
        db, request=request, action="complete",
        entity_type="appointment", entity_id=appt_id, user_id=user.id,
        changes={"actual_price": str(price)},
    )
    return RedirectResponse(
        url=f"/appointments/{appt_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/appointments/{appt_id}/cancel")
async def cancel_appointment(
    request: Request,
    appt_id: int,
    user: User = Depends(require_master_or_admin),
    db: AsyncSession = Depends(get_session),
):
    form = dict(await request.form())
    reason = opt_str(form, "reason")
    if not reason:
        raise HTTPException(status_code=400, detail="Причина отмены обязательна")

    try:
        await AppointmentService(db).cancel(
            appt_id,
            AppointmentCancelSchema(reason=reason),
            user.id,
            _is_admin(user),
        )
    except (
        AppointmentNotFound,
        AppointmentForbidden,
        IllegalStatusTransition,
    ) as exc:
        raise _map_lifecycle_error(exc)
    await audit(
        db, request=request, action="cancel",
        entity_type="appointment", entity_id=appt_id, user_id=user.id,
        changes={"reason": reason},
    )
    return RedirectResponse(
        url=f"/appointments/{appt_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/appointments/{appt_id}/reschedule")
async def reschedule_appointment(
    request: Request,
    appt_id: int,
    user: User = Depends(require_master_or_admin),
    db: AsyncSession = Depends(get_session),
):
    form = dict(await request.form())
    try:
        data = AppointmentRescheduleSchema(
            start_datetime=_parse_iso(form, "start_datetime"),
            end_datetime=_parse_iso(form, "end_datetime"),
            master_id=opt_int(form, "master_id") or 0,
        )
    except (ValidationError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    try:
        await AppointmentService(db).reschedule(
            appt_id, data, user.id, _is_admin(user)
        )
    except (
        AppointmentNotFound,
        AppointmentForbidden,
        IllegalStatusTransition,
        SlotConflict,
    ) as exc:
        raise _map_lifecycle_error(exc)
    return RedirectResponse(
        url=f"/appointments/{appt_id}", status_code=status.HTTP_303_SEE_OTHER
    )


# ---- import (admin only) ----


@router.get("/appointments/import")
async def import_form(request: Request, user: User = Depends(require_admin)):
    return get_templates().TemplateResponse(
        "appointments/import.html",
        template_ctx(request, user, result=None, errors=None),
    )


@router.post("/appointments/import")
async def import_history(
    request: Request,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    form = dict(await request.form())
    csv_text = form.get("csv_text", "") or ""
    if not csv_text.strip():
        return get_templates().TemplateResponse(
            "appointments/import.html",
            template_ctx(
                request, user, result=None, errors=["CSV пуст"]
            ),
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    rows = ImportService.parse_csv(csv_text)
    inserted, errors = await ImportService(db).bulk_create_completed(
        rows, created_by=user.id
    )
    return get_templates().TemplateResponse(
        "appointments/import.html",
        template_ctx(
            request,
            user,
            result={"inserted": inserted, "total_rows": len(rows)},
            errors=[str(e) for e in errors],
        ),
    )


# ---- calendar ----


def _group_by_master_hour(
    appts: list, hours: range
) -> dict[tuple[int, int], list]:
    """Группировка для шаблона calendar.html: ключ (master_id, hour) → список."""
    out: dict[tuple[int, int], list] = defaultdict(list)
    for a in appts:
        h = a.start_datetime.hour
        if h in hours:
            out[(a.master_id, h)].append(a)
    return out


@router.get("/appointments/view/calendar")
async def calendar(
    request: Request,
    date_str: str = "",
    view: str = "day",
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    today = datetime.now(timezone.utc).date()
    target = date.fromisoformat(date_str) if date_str else today

    if view == "week":
        # Неделя начинается с понедельника (target.weekday() = 0..6).
        start = target - timedelta(days=target.weekday())
        days = [start + timedelta(days=i) for i in range(7)]
    else:
        days = [target]

    master_filter_id = master_scope(user)
    masters_q = select(User).where(
        User.role == ROLE_MASTER, User.is_active.is_(True)
    ).order_by(User.full_name)
    if master_filter_id is not None:
        masters_q = masters_q.where(User.id == master_filter_id)
    masters = list((await db.execute(masters_q)).scalars())

    svc = AppointmentService(db)
    items_by_day: dict[date, list] = {}
    for d in days:
        items_by_day[d] = await svc.list_for_day(d, master_id=master_filter_id)

    hours = range(8, 22)
    grouped_by_day = {
        d: _group_by_master_hour(items_by_day[d], hours) for d in days
    }

    return get_templates().TemplateResponse(
        "appointments/calendar.html",
        template_ctx(
            request,
            user,
            view=view,
            days=days,
            masters=masters,
            hours=list(hours),
            grouped_by_day=grouped_by_day,
            today=today,
            prev_date=(days[0] - timedelta(days=1 if view == "day" else 7)).isoformat(),
            next_date=(days[-1] + timedelta(days=1 if view == "day" else 1)).isoformat(),
        ),
    )
