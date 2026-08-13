"""Роуты машин (вложены в /clients/{id}). Редактирует только admin."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_session
from src.core.dependencies import require_admin
from src.core.forms import opt_int, opt_str
from src.models.user import User
from src.schemas.car import CarCreateSchema
from src.services.car_service import CarHasAppointments, CarService

router = APIRouter()


def _form_to_schema(form: dict, client_id: int) -> CarCreateSchema:
    return CarCreateSchema(
        client_id=client_id,
        brand=form.get("brand", ""),
        model=form.get("model", ""),
        year=opt_int(form, "year"),
        color=opt_str(form, "color"),
        plate_number=opt_str(form, "plate_number"),
        vin=opt_str(form, "vin"),
        notes=opt_str(form, "notes"),
    )


@router.post("/clients/{client_id}/cars")
async def create_car(
    request: Request,
    client_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    form = dict(await request.form())
    try:
        data = _form_to_schema(form, client_id)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    await CarService(db).create(data)
    return RedirectResponse(
        url=f"/clients/{client_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/cars/{car_id}/edit")
async def update_car(
    request: Request,
    car_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    svc = CarService(db)
    car = await svc.get(car_id)
    if car is None:
        raise HTTPException(status_code=404, detail="Машина не найдена")

    form = dict(await request.form())
    try:
        data = _form_to_schema(form, car.client_id)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    await svc.update(car_id, data)
    return RedirectResponse(
        url=f"/clients/{car.client_id}", status_code=status.HTTP_303_SEE_OTHER
    )


@router.post("/cars/{car_id}/delete")
async def delete_car(
    car_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_session),
):
    svc = CarService(db)
    car = await svc.get(car_id)
    if car is None:
        raise HTTPException(status_code=404, detail="Машина не найдена")

    client_id = car.client_id
    try:
        await svc.delete(car)
    except CarHasAppointments as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Нельзя удалить машину: на неё есть {exc.count} записей. Архивируйте клиента или редактируйте машину.",
        )

    return RedirectResponse(
        url=f"/clients/{client_id}", status_code=status.HTTP_303_SEE_OTHER
    )
