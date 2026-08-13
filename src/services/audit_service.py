"""AuditService — журнал событий для compliance/расследований."""

from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.audit_log import AuditLog


class AuditService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def log(
        self,
        *,
        action: str,
        entity_type: str,
        entity_id: int | None,
        user_id: int | None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        changes: dict[str, Any] | None = None,
    ) -> AuditLog:
        log = AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            changes=changes,
        )
        self.session.add(log)
        # flush, не commit — вызывающий код решает, объединять ли с бизнес-
        # транзакцией или коммитить отдельно. Сейчас все вызовы идут через
        # src/core/audit.py:audit(), который коммитит сам после успешной
        # бизнес-операции (отдельная транзакция; жертвуем атомарностью ради
        # того, чтобы крах журнала не отменял основной флоу).
        await self.session.flush()
        return log

    async def list_recent(
        self, page: int = 1, per_page: int = 50
    ) -> tuple[list[AuditLog], int]:
        total = await self.session.scalar(select(func.count(AuditLog.id))) or 0
        stmt = (
            select(AuditLog)
            .order_by(desc(AuditLog.created_at))
            .limit(per_page)
            .offset((page - 1) * per_page)
        )
        items = list((await self.session.execute(stmt)).scalars())
        return items, total
