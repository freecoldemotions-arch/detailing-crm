"""Тесты AuditService и /audit роутов."""

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.models.audit_log import AuditLog
from src.services.audit_service import AuditService


async def test_audit_log_creates_record(db_session, admin_user):
    svc = AuditService(db_session)
    await svc.log(
        action="create_client",
        entity_type="client",
        entity_id=42,
        user_id=admin_user.id,
        ip_address="127.0.0.1",
        user_agent="pytest",
        changes={"full_name": [None, "X"]},
    )
    await db_session.commit()

    rows = list(
        (await db_session.execute(select(AuditLog))).scalars()
    )
    assert len(rows) == 1
    assert rows[0].action == "create_client"
    assert rows[0].user_id == admin_user.id
    assert rows[0].changes == {"full_name": [None, "X"]}


async def test_master_cannot_view_audit(override_main_db, master_user, login):
    sid = await login(master_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/audit", cookies={"session_id": sid})
    assert r.status_code == 403


async def test_admin_views_audit_page(override_main_db, admin_user, login):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/audit", cookies={"session_id": sid})
    assert r.status_code == 200
    assert "Журнал" in r.text


async def test_login_writes_audit_record(
    override_main_db, admin_user, db_session
):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/login",
            data={"email": "adm@x.ru", "password": "p" * 8},
            follow_redirects=False,
        )
    assert r.status_code == 303

    await db_session.commit()  # синхронизация: лог пишется в той же сессии
    rows = list((await db_session.execute(select(AuditLog))).scalars())
    actions = {r.action for r in rows}
    assert "login" in actions
