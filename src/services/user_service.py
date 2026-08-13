"""Сервис управления пользователями (только admin использует)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.security import hash_password
from src.models.user import User
from src.schemas.user import UserCreateSchema


class DuplicateEmail(Exception):
    def __init__(self, existing_id: int):
        self.existing_id = existing_id
        super().__init__(f"user with this email exists: id={existing_id}")


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: UserCreateSchema) -> User:
        result = await self.session.execute(
            select(User).where(User.email == data.email)
        )
        dup = result.scalar_one_or_none()
        if dup is not None:
            raise DuplicateEmail(dup.id)

        user = User(
            email=data.email,
            full_name=data.full_name,
            role=data.role,
            phone=data.phone,
            password_hash=hash_password(data.password),
        )
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def list_all(self) -> list[User]:
        return list(
            (await self.session.execute(select(User).order_by(User.id))).scalars()
        )

    async def get(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def set_role(self, user: User, role: str) -> User:
        """Принимает уже загруженный User, чтобы не делать лишний SELECT."""
        user.role = role
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def set_active(self, user: User, is_active: bool) -> User:
        """Блокировка через is_active=false. При is_active=false текущие сессии
        становятся невалидны (в get_user_by_session фильтр User.is_active)."""
        user.is_active = is_active
        await self.session.commit()
        await self.session.refresh(user)
        return user
