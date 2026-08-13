"""Удаление протухших сессий.

Запуск: docker compose run --rm app python -m scripts.cleanup_sessions
Cron: каждые сутки в 03:00.
"""

import asyncio
import sys
from datetime import datetime, timezone

from sqlalchemy import delete

from src.core.database import AsyncSessionLocal
from src.models.session import Session as DBSession


async def main() -> int:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            delete(DBSession).where(
                DBSession.expires_at < datetime.now(timezone.utc)
            )
        )
        await session.commit()
        print(f"Deleted {result.rowcount} expired sessions")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
