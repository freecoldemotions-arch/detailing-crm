"""Сервис авторизации: проверка пары email+password, жизненный цикл сессий в БД."""

import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.core.security import generate_session_id, verify_password
from src.models.session import Session as DBSession
from src.models.user import User


class InvalidCredentials(Exception):
    """Поднимается, если email/пароль неверны или пользователь деактивирован.

    В сообщении не различаем "юзер не найден" и "пароль неверен" — это защита
    от перебора email-ов (user enumeration).
    """


class AuthService:
    """Стейтлес-сервис, конструируется per-request с db_session."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def authenticate(self, email: str, password: str) -> User:
        """Возвращает User, если email+пароль валидны и юзер активен.

        Бросает InvalidCredentials во всех остальных случаях.
        """
        result = await self.session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None or not user.is_active:
            raise InvalidCredentials("invalid credentials")
        # bcrypt rounds=12 ~150-300 мс CPU. В asyncio.to_thread, чтобы не
        # блокировать event loop — иначе один логин подвешивает все запросы воркера.
        ok = await asyncio.to_thread(verify_password, password, user.password_hash)
        if not ok:
            raise InvalidCredentials("invalid credentials")
        return user

    async def create_session(
        self,
        user_id: int,
        ip_address: str | None,
        user_agent: str | None,
    ) -> str:
        """Создаёт строку в sessions, возвращает session_id (64 hex).

        expires_at = now + SESSION_LIFETIME_DAYS из настроек.
        """
        sid = generate_session_id()
        expires = datetime.now(timezone.utc) + timedelta(
            days=settings.session_lifetime_days
        )
        db_sess = DBSession(
            session_id=sid,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=expires,
        )
        self.session.add(db_sess)
        await self.session.commit()
        return sid

    async def get_user_by_session(self, session_id: str) -> User | None:
        """Возвращает активного юзера по session_id, если сессия не протухла."""
        now = datetime.now(timezone.utc)
        stmt = (
            select(User)
            .join(DBSession, DBSession.user_id == User.id)
            .where(
                DBSession.session_id == session_id,
                DBSession.expires_at > now,
                User.is_active.is_(True),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_session(self, session_id: str) -> None:
        """Логаут — убираем сессию из БД."""
        await self.session.execute(
            delete(DBSession).where(DBSession.session_id == session_id)
        )
        await self.session.commit()
