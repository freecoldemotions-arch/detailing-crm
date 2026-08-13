"""Универсальный пагинатор для списков."""

from dataclasses import dataclass
from math import ceil
from typing import TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

T = TypeVar("T")


@dataclass(frozen=True)
class Page:
    items: list
    total: int
    page: int
    per_page: int

    @property
    def total_pages(self) -> int:
        return max(1, ceil(self.total / self.per_page))

    @property
    def has_prev(self) -> bool:
        return self.page > 1

    @property
    def has_next(self) -> bool:
        return self.page < self.total_pages


async def paginate(
    session: AsyncSession,
    stmt: Select,
    page: int = 1,
    per_page: int = 50,
) -> Page:
    """Возвращает Page(items, total, page, per_page) для данного SELECT."""
    page = max(1, page)
    per_page = max(1, min(per_page, 200))

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await session.scalar(count_stmt) or 0

    items = list(
        (
            await session.execute(
                stmt.limit(per_page).offset((page - 1) * per_page)
            )
        ).scalars()
    )
    return Page(items=items, total=total, page=page, per_page=per_page)
