"""Тесты прав ролей (admin/master).

Сейчас покрывает только базовый случай через test_dependencies (require_admin
отбрасывает мастера на 403). Полный тест /users — когда появятся роуты
управления пользователями (Phase 4 / отдельная задача 4.7).

Заглушка ниже фиксит контракт: master НЕ может попасть на admin-only роуты.
Когда появится /users, дописать конкретный тест туда же.
"""

from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from src.core.database import get_session
from src.core.dependencies import require_admin
from src.core.security import hash_password
from src.models.user import User
from src.services.auth_service import AuthService


def _make_admin_only_app():
    app = FastAPI()

    @app.get("/admin-only-endpoint")
    async def _h(_: User = Depends(require_admin)):
        return {"ok": True}

    return app


async def test_master_cannot_access_admin_only_endpoint(db_session):
    app = _make_admin_only_app()
    app.dependency_overrides[get_session] = lambda: db_session

    master = User(
        email="m@x.ru",
        password_hash=hash_password("p" * 8),
        full_name="M",
        role="master",
    )
    db_session.add(master)
    await db_session.commit()
    await db_session.refresh(master)
    sid = await AuthService(db_session).create_session(master.id, None, None)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/admin-only-endpoint", cookies={"session_id": sid})
    assert r.status_code == 403


async def test_admin_can_access_admin_only_endpoint(db_session):
    app = _make_admin_only_app()
    app.dependency_overrides[get_session] = lambda: db_session

    admin = User(
        email="a@x.ru",
        password_hash=hash_password("p" * 8),
        full_name="A",
        role="admin",
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)
    sid = await AuthService(db_session).create_session(admin.id, None, None)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/admin-only-endpoint", cookies={"session_id": sid})
    assert r.status_code == 200
