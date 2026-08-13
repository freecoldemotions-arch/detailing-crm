from httpx import ASGITransport, AsyncClient

from src.main import app


async def test_login_success_sets_cookie_and_redirects(override_main_db, admin_user):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/login",
            data={"email": "adm@x.ru", "password": "p" * 8},
            follow_redirects=False,
        )
    assert r.status_code in (302, 303)
    assert "session_id" in r.cookies


async def test_login_wrong_password_returns_400(override_main_db, admin_user):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/login",
            data={"email": "adm@x.ru", "password": "wrong"},
            follow_redirects=False,
        )
    assert r.status_code == 400
    assert "session_id" not in r.cookies


async def test_login_unknown_email_returns_400(override_main_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/login",
            data={"email": "nope@x.ru", "password": "xx"},
            follow_redirects=False,
        )
    assert r.status_code == 400


async def test_logout_redirects_and_clears_cookie(override_main_db, admin_user):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/login",
            data={"email": "adm@x.ru", "password": "p" * 8},
            follow_redirects=False,
        )
        sid = r.cookies["session_id"]
        r2 = await ac.post(
            "/logout", cookies={"session_id": sid}, follow_redirects=False
        )
    assert r2.status_code in (302, 303)
    assert r2.cookies.get("session_id") in (None, "")
