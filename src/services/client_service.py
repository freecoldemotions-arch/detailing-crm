"""Сервис клиентов: создание (с dedupe по телефону), обновление, архивация, поиск."""

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.client import Client
from src.schemas.client import ClientCreateSchema, ClientUpdateSchema


class DuplicatePhone(Exception):
    """Поднимается при попытке создать клиента с уже существующим phone_main.

    `existing_id` — id существующего клиента, чтобы UI мог предложить открыть его.
    """

    def __init__(self, existing_id: int):
        self.existing_id = existing_id
        super().__init__(f"client with this phone exists: id={existing_id}")


class ClientService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: ClientCreateSchema, created_by: int) -> Client:
        existing = await self.session.execute(
            select(Client).where(Client.phone_main == data.phone_main)
        )
        dup = existing.scalar_one_or_none()
        if dup is not None:
            raise DuplicatePhone(dup.id)

        client = Client(**data.model_dump(), created_by=created_by)
        self.session.add(client)
        await self.session.commit()
        await self.session.refresh(client)
        return client

    async def get(self, client_id: int) -> Client | None:
        return await self.session.get(Client, client_id)

    async def update(self, client_id: int, data: ClientUpdateSchema) -> Client | None:
        client = await self.get(client_id)
        if client is None:
            return None

        # Проверка dedupe только если phone_main меняется.
        if data.phone_main != client.phone_main:
            existing = await self.session.execute(
                select(Client).where(Client.phone_main == data.phone_main)
            )
            dup = existing.scalar_one_or_none()
            if dup is not None and dup.id != client_id:
                raise DuplicatePhone(dup.id)

        for field, value in data.model_dump().items():
            setattr(client, field, value)
        await self.session.commit()
        await self.session.refresh(client)
        return client

    async def archive(self, client_id: int) -> Client | None:
        """Soft-delete: ставит is_active=false. Никогда не удаляем физически."""
        client = await self.get(client_id)
        if client is None:
            return None
        client.is_active = False
        await self.session.commit()
        await self.session.refresh(client)
        return client

    async def list_active(
        self, master_id: int | None = None, limit: int = 100
    ) -> list[Client]:
        """Список активных клиентов. master_id — фильтр для роли master."""
        stmt = select(Client).where(Client.is_active.is_(True))
        if master_id is not None:
            stmt = stmt.where(Client.assigned_master_id == master_id)
        stmt = stmt.order_by(Client.created_at.desc()).limit(limit)
        return list((await self.session.execute(stmt)).scalars())

    async def search(
        self, query: str, master_id: int | None = None, limit: int = 50
    ) -> list[Client]:
        """Поиск по части имени или телефону.

        ILIKE с % с двух сторон — Postgres использует GIN trigram индекс
        ix_clients_full_name_trgm (миграция 791cb803b8cb).
        """
        stmt = select(Client).where(Client.is_active.is_(True))
        q = query.strip()
        if q:
            pattern = f"%{q}%"
            stmt = stmt.where(
                or_(
                    Client.full_name.ilike(pattern),
                    Client.phone_main.like(pattern),
                )
            )
        if master_id is not None:
            stmt = stmt.where(Client.assigned_master_id == master_id)
        stmt = stmt.order_by(Client.full_name).limit(limit)
        return list((await self.session.execute(stmt)).scalars())
