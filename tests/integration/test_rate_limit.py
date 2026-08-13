from httpx import ASGITransport, AsyncClient

from src.main import app


async def test_6th_login_attempt_blocked(override_main_db):
    """5 попыток допускаются (даже неуспешных), 6-я — 429."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        statuses = []
        for _ in range(5):
            r = await ac.post(
                "/login",
                data={"email": "x@y.ru", "password": "wrong"},
                follow_redirects=False,
            )
            statuses.append(r.status_code)
        r6 = await ac.post(
            "/login",
            data={"email": "x@y.ru", "password": "wrong"},
            follow_redirects=False,
        )
    assert all(s != 429 for s in statuses)
    assert r6.status_code == 429
