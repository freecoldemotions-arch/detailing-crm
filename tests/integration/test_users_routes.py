"""Тесты роутов /users (admin only)."""

from httpx import ASGITransport, AsyncClient

from src.main import app


async def test_master_cannot_get_users_list(
    override_main_db, master_user, login
):
    sid = await login(master_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/users", cookies={"session_id": sid})
    assert r.status_code == 403


async def test_admin_can_get_users_list(override_main_db, admin_user, login):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/users", cookies={"session_id": sid})
    assert r.status_code == 200
    assert "adm@x.ru" in r.text


async def test_admin_can_create_master(
    override_main_db, admin_user, login, csrf_token
):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/users",
            data={
                "csrf_token": csrf_token,
                "email": "new@x.ru",
                "full_name": "Новый Мастер",
                "role": "master",
                "password": "secret123",
            },
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 303


async def test_admin_cannot_block_self(
    override_main_db, admin_user, login, csrf_token
):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            f"/users/{admin_user.id}/block",
            data={"csrf_token": csrf_token},
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 400


async def test_admin_can_block_master(
    override_main_db, admin_user, master_user, login, csrf_token, db_session
):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            f"/users/{master_user.id}/block",
            data={"csrf_token": csrf_token},
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 303

    await db_session.refresh(master_user)
    assert master_user.is_active is False
