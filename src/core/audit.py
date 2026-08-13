"""Утилита для записи audit-логов из роутов.

Передаём `request` чтобы достать IP и user-agent. Запись и коммит идут
после успешной бизнес-операции — если бизнес-логика упала с исключением,
лог не пишется.
"""

from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.services.audit_service import AuditService


def _request_meta(request: Request | None) -> tuple[str | None, str | None]:
    if request is None:
        return None, None
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return ip, ua


async def audit(
    db: AsyncSession,
    *,
    request: Request | None,
    action: str,
    entity_type: str,
    entity_id: int | None,
    user_id: int | None,
    changes: dict[str, Any] | None = None,
) -> None:
    """Пишет запись в audit_logs и коммитит.

    Не должно влиять на бизнес-флоу: при сбое логирования — глотаем
    исключение в лог приложения (loguru), но не падаем.
    """
    ip, ua = _request_meta(request)
    try:
        await AuditService(db).log(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=user_id,
            ip_address=ip,
            user_agent=ua,
            changes=changes,
        )
        await db.commit()
    except Exception as exc:  # pragma: no cover
        from loguru import logger

        logger.warning(f"audit log failed for {action} {entity_type}: {exc}")
