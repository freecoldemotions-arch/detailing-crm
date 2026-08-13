from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from src.core.database import get_session
from src.core.dependencies import get_current_user, require_admin
from src.core.security import hash_password
from src.models.user import User
from src.services.auth_service import AuthService


def _make_app():
    app = FastAPI()

    @app.get("/me")
    async def me(u: User = Depends(get_current_user)):
        return {"email": u.email, "role": u.role}

    @app.get("/admin")
    async def adm(_: User = Depends(require_admin)):
        return {"ok": True}

    return app


async def test_get_current_user_no_cookie(db_session):
    app = _make_app()
    app.dependency_overrides[get_session] = lambda: db_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/me")
    assert r.status_code == 401


async def test_get_current_user_valid_cookie(db_session):
    app = _make_app()
    app.dependency_overrides[get_session] = lambda: db_session

    u = User(
        email="m@x.ru",
        password_hash=hash_password("p" * 8),
        full_name="M",
        role="master",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    sid = await AuthService(db_session).create_session(u.id, "1.1.1.1", "test")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/me", cookies={"session_id": sid})
    assert r.status_code == 200
    assert r.json()["role"] == "master"


async def test_get_current_user_invalid_session(db_session):
    app = _make_app()
    app.dependency_overrides[get_session] = lambda: db_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/me", cookies={"session_id": "0" * 64})
    assert r.status_code == 401


async def test_require_admin_rejects_master(db_session):
    app = _make_app()
    app.dependency_overrides[get_session] = lambda: db_session

    u = User(
        email="m@x.ru",
        password_hash=hash_password("p" * 8),
        full_name="M",
        role="master",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    sid = await AuthService(db_session).create_session(u.id, "1.1.1.1", "test")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/admin", cookies={"session_id": sid})
    assert r.status_code == 403


async def test_require_admin_accepts_admin(db_session):
    app = _make_app()
    app.dependency_overrides[get_session] = lambda: db_session

    u = User(
        email="a@x.ru",
        password_hash=hash_password("p" * 8),
        full_name="A",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    sid = await AuthService(db_session).create_session(u.id, "1.1.1.1", "test")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/admin", cookies={"session_id": sid})
    assert r.status_code == 200
