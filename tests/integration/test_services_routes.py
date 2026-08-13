"""Тесты роутов каталога услуг (admin only)."""

from httpx import ASGITransport, AsyncClient

from src.main import app


async def test_master_cannot_view_services(override_main_db, master_user, login):
    sid = await login(master_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/services", cookies={"session_id": sid})
    assert r.status_code == 403


async def test_admin_can_create_service(
    override_main_db, admin_user, login, csrf_token
):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/services",
            data={
                "csrf_token": csrf_token,
                "name": "Тонировка задних стёкол",
                "price_from": "5000",
                "price_to": "8000",
                "duration_hours": "2.5",
            },
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 303


async def test_create_service_price_to_less_than_from_rejected(
    override_main_db, admin_user, login, csrf_token
):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/services",
            data={
                "csrf_token": csrf_token,
                "name": "Х",
                "price_from": "1000",
                "price_to": "500",
            },
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 400
