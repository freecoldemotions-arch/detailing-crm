"""Сервис каталога услуг: CRUD + soft-delete (физическое удаление сломало бы
старые appointments, у них service_id с ondelete по умолчанию NO ACTION)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.service import Service
from src.schemas.service import ServiceCreateSchema, ServiceUpdateSchema


class CatalogService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ServiceCreateSchema) -> Service:
        svc = Service(**data.model_dump())
        self.session.add(svc)
        await self.session.commit()
        await self.session.refresh(svc)
        return svc

    async def get(self, service_id: int) -> Service | None:
        return await self.session.get(Service, service_id)

    async def update(
        self, service_id: int, data: ServiceUpdateSchema
    ) -> Service | None:
        svc = await self.get(service_id)
        if svc is None:
            return None
        for field, value in data.model_dump().items():
            setattr(svc, field, value)
        await self.session.commit()
        await self.session.refresh(svc)
        return svc

    async def archive(self, service_id: int) -> Service | None:
        """Soft-delete: is_active=false. Старые appointments сохраняют ссылку."""
        svc = await self.get(service_id)
        if svc is None:
            return None
        svc.is_active = False
        await self.session.commit()
        await self.session.refresh(svc)
        return svc

    async def list_active(self) -> list[Service]:
        stmt = select(Service).where(Service.is_active.is_(True)).order_by(Service.name)
        return list((await self.session.execute(stmt)).scalars())

    async def list_all(self) -> list[Service]:
        """Включая архивные — для админки."""
        return list(
            (await self.session.execute(select(Service).order_by(Service.name))).scalars()
        )
