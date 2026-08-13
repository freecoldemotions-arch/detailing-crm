"""Тесты универсального пагинатора."""

from sqlalchemy import select

from src.core.pagination import paginate
from src.core.security import hash_password
from src.models.user import User


async def test_paginate_returns_page_object(db_session):
    for i in range(15):
        db_session.add(
            User(
                email=f"u{i}@x.ru",
                password_hash=hash_password("p" * 8),
                full_name=f"U{i}",
                role="master",
            )
        )
    await db_session.commit()

    stmt = select(User).order_by(User.id)
    p1 = await paginate(db_session, stmt, page=1, per_page=10)
    assert p1.total == 15
    assert len(p1.items) == 10
    assert p1.total_pages == 2
    assert p1.has_next is True
    assert p1.has_prev is False

    p2 = await paginate(db_session, stmt, page=2, per_page=10)
    assert len(p2.items) == 5
    assert p2.has_next is False
    assert p2.has_prev is True


async def test_paginate_empty(db_session):
    stmt = select(User).where(User.id == -1)
    p = await paginate(db_session, stmt, page=1, per_page=10)
    assert p.total == 0
    assert p.items == []
    assert p.total_pages == 1


async def test_paginate_clamps_per_page(db_session):
    """per_page > 200 обрезается, чтобы не отдать миллион строк случайно."""
    stmt = select(User)
    p = await paginate(db_session, stmt, page=1, per_page=999)
    assert p.per_page == 200
