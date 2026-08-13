"""UI-тесты Phase 3: рендер логина, dashboard, error pages, HTMX-фрагменты."""

from httpx import ASGITransport, AsyncClient

from src.core.security import hash_password
from src.main import app
from src.models.user import User
from src.services.auth_service import AuthService


async def test_get_login_renders_form():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/login")
    assert r.status_code == 200
    assert "form" in r.text.lower()
    assert 'name="email"' in r.text
    assert 'name="csrf_token"' in r.text


async def test_post_login_wrong_password_renders_error_in_form(
    override_main_db, db_session
):
    u = User(
        email="a@b.ru",
        password_hash=hash_password("pass1234"),
        full_name="A",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/login",
            data={"email": "a@b.ru", "password": "wrong"},
            follow_redirects=False,
        )
    assert r.status_code == 400
    assert "Неверный email или пароль" in r.text


async def test_root_without_session_redirects_to_login():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"].startswith("/login")


async def test_root_with_session_renders_dashboard(override_main_db, db_session):
    u = User(
        email="a@b.ru",
        password_hash=hash_password("p" * 8),
        full_name="Иван Иванов",
        role="admin",
    )
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    sid = await AuthService(db_session).create_session(u.id, None, None)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/", cookies={"session_id": sid})
    assert r.status_code == 200
    assert "Иван Иванов" in r.text
    assert "Главная" in r.text


async def test_404_renders_error_page():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/no-such-route")
    assert r.status_code == 404
    assert "404" in r.text


async def test_htmx_request_returns_error_fragment():
    """При HX-Request: true ошибка приходит фрагментом, а не полной страницей."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/no-such-route", headers={"HX-Request": "true"})
    assert r.status_code == 404
    assert "<html" not in r.text.lower()
    assert "Ошибка 404" in r.text
