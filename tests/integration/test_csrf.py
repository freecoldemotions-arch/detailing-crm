from httpx import ASGITransport, AsyncClient

from src.main import app


async def test_get_request_passes_through():
    """Безопасные методы (GET) не требуют CSRF."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/health")
    assert r.status_code == 200


async def test_post_login_exempt_from_csrf(override_main_db):
    """POST /login в EXEMPT_PATHS — не требует CSRF (там и так нет сессии)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/login",
            data={"email": "x@y.ru", "password": "wrong"},
            follow_redirects=False,
        )
    # 400 (неверный пароль), не 403 (CSRF)
    assert r.status_code == 400


async def test_post_to_protected_path_without_token_returns_403():
    """Несуществующий /clients требует CSRF (даже если 404 был бы потом)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post("/clients", data={"x": "y"}, follow_redirects=False)
    # Middleware отрабатывает до роутинга
    assert r.status_code == 403


async def test_post_with_matching_csrf_passes_middleware():
    """Двойная подача (cookie + form-field) — middleware пропускает дальше.

    /clients не существует → 404, но это значит что CSRF-проверка пройдена.
    """
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        token = "deadbeef" * 8  # 64 hex
        r = await ac.post(
            "/clients",
            data={"csrf_token": token, "x": "y"},
            cookies={"csrf_token": token},
            follow_redirects=False,
        )
    assert r.status_code in (404, 405)


async def test_post_with_csrf_header_passes_middleware():
    """Альтернатива форме — заголовок X-CSRF-Token (для AJAX)."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        token = "cafebabe" * 8
        r = await ac.post(
            "/clients",
            json={"x": "y"},
            cookies={"csrf_token": token},
            headers={"X-CSRF-Token": token},
            follow_redirects=False,
        )
    assert r.status_code in (404, 405)
