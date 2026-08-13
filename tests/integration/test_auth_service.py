import pytest

from src.core.security import hash_password
from src.models.user import User
from src.services.auth_service import AuthService, InvalidCredentials


async def test_authenticate_success(db_session):
    u = User(
        email="a@b.ru",
        password_hash=hash_password("pass1234"),
        full_name="A",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()

    svc = AuthService(db_session)
    user = await svc.authenticate("a@b.ru", "pass1234")
    assert user.email == "a@b.ru"


async def test_authenticate_wrong_password(db_session):
    u = User(
        email="a@b.ru",
        password_hash=hash_password("pass1234"),
        full_name="A",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()

    svc = AuthService(db_session)
    with pytest.raises(InvalidCredentials):
        await svc.authenticate("a@b.ru", "wrong")


async def test_authenticate_unknown_user(db_session):
    svc = AuthService(db_session)
    with pytest.raises(InvalidCredentials):
        await svc.authenticate("nope@b.ru", "x")


async def test_authenticate_inactive_user(db_session):
    u = User(
        email="a@b.ru",
        password_hash=hash_password("pass1234"),
        full_name="A",
        role="admin",
        is_active=False,
    )
    db_session.add(u)
    await db_session.commit()

    svc = AuthService(db_session)
    with pytest.raises(InvalidCredentials):
        await svc.authenticate("a@b.ru", "pass1234")


async def test_create_session_returns_64_hex(db_session):
    u = User(
        email="a@b.ru",
        password_hash=hash_password("p" * 8),
        full_name="A",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)

    svc = AuthService(db_session)
    sid = await svc.create_session(
        user_id=u.id, ip_address="127.0.0.1", user_agent="pytest"
    )
    assert len(sid) == 64
    int(sid, 16)


async def test_get_user_by_session_returns_user(db_session):
    u = User(
        email="a@b.ru",
        password_hash=hash_password("p" * 8),
        full_name="A",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)

    svc = AuthService(db_session)
    sid = await svc.create_session(user_id=u.id, ip_address=None, user_agent=None)

    found = await svc.get_user_by_session(sid)
    assert found is not None
    assert found.id == u.id


async def test_get_user_by_session_unknown_returns_none(db_session):
    svc = AuthService(db_session)
    found = await svc.get_user_by_session("0" * 64)
    assert found is None


async def test_delete_session_removes_it(db_session):
    u = User(
        email="a@b.ru",
        password_hash=hash_password("p" * 8),
        full_name="A",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)

    svc = AuthService(db_session)
    sid = await svc.create_session(user_id=u.id, ip_address=None, user_agent=None)

    await svc.delete_session(sid)

    assert await svc.get_user_by_session(sid) is None
