"""FastAPI dependencies для авторизации.

Используются как `user: User = Depends(get_current_user)` в роутах.
"""

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.constants import ALL_ROLES, ROLE_ADMIN, SESSION_COOKIE
from src.core.database import get_session
from src.models.user import User
from src.services.auth_service import AuthService


async def get_current_user(
    session_id: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: AsyncSession = Depends(get_session),
) -> User:
    """Достаёт пользователя по cookie session_id. 401 если нет/протухла."""
    if not session_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated"
        )
    user = await AuthService(db).get_user_by_session(session_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired"
        )
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    """403, если у пользователя роль не admin."""
    if user.role != ROLE_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Admins only"
        )
    return user


async def require_master_or_admin(user: User = Depends(get_current_user)) -> User:
    """403 для всех ролей кроме admin/master (на будущее, если появится reception)."""
    if user.role not in ALL_ROLES:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return user


def master_scope(user: User) -> int | None:
    """Возвращает user.id для роли master, иначе None.

    Используется как фильтр "видит только своё" в списках clients/appointments.
    """
    from src.core.constants import ROLE_MASTER

    return user.id if user.role == ROLE_MASTER else None
