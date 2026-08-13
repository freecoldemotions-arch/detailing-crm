"""Сервис машин: CRUD, удаление запрещено если есть appointments на машину."""

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.appointment import Appointment
from src.models.car import Car
from src.schemas.car import CarCreateSchema, CarUpdateSchema


class CarHasAppointments(Exception):
    """Удаление машины запрещено, если на неё есть appointments."""

    def __init__(self, count: int):
        self.count = count
        super().__init__(f"car has {count} appointments, cannot delete")


class CarService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: CarCreateSchema) -> Car:
        car = Car(**data.model_dump())
        self.session.add(car)
        await self.session.commit()
        await self.session.refresh(car)
        return car

    async def get(self, car_id: int) -> Car | None:
        return await self.session.get(Car, car_id)

    async def list_by_client(self, client_id: int) -> list[Car]:
        stmt = select(Car).where(Car.client_id == client_id).order_by(Car.id)
        return list((await self.session.execute(stmt)).scalars())

    async def update(self, car_id: int, data: CarUpdateSchema) -> Car | None:
        car = await self.get(car_id)
        if car is None:
            return None
        for field, value in data.model_dump().items():
            setattr(car, field, value)
        await self.session.commit()
        await self.session.refresh(car)
        return car

    async def delete(self, car: Car) -> None:
        """Удаляет машину. Если есть appointments на неё — CarHasAppointments.

        FK appointments.car_id без CASCADE — иначе потеряли бы историю работ.
        Принимает уже загруженный объект, чтобы не делать повторный SELECT.
        """
        has_appointments = await self.session.scalar(
            select(exists().where(Appointment.car_id == car.id))
        )
        if has_appointments:
            from sqlalchemy import func

            count = await self.session.scalar(
                select(func.count(Appointment.id)).where(Appointment.car_id == car.id)
            )
            raise CarHasAppointments(count or 0)

        await self.session.delete(car)
        await self.session.commit()
