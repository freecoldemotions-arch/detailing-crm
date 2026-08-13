from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from src.models.session import Session as DBSession
from src.models.user import User


async def test_create_session(db_session):
    user = User(email="x@y.ru", password_hash="h", full_name="X", role="admin")
    db_session.add(user)
    await db_session.flush()

    sess = DBSession(
        session_id="a" * 64,
        user_id=user.id,
        ip_address="127.0.0.1",
        user_agent="pytest",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db_session.add(sess)
    await db_session.commit()

    result = await db_session.execute(
        select(DBSession).where(DBSession.session_id == "a" * 64)
    )
    found = result.scalar_one()
    assert found.user_id == user.id
