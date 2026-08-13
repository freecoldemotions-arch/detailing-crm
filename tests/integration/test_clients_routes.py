"""Интеграционные тесты роутов клиентов."""

from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.client import Client


async def test_get_clients_requires_auth(override_main_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/clients", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"].startswith("/login")


async def test_admin_can_create_client(override_main_db, admin_user, login, csrf_token):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/clients",
            data={
                "csrf_token": csrf_token,
                "full_name": "Иван Иванов",
                "phone_main": "+79991234567",
                "source": "instagram",
                "consent_personal_data": "true",
            },
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 303
    assert r.headers["location"].startswith("/clients/")


async def test_master_cannot_create_client(
    override_main_db, master_user, login, csrf_token
):
    sid = await login(master_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/clients",
            data={
                "csrf_token": csrf_token,
                "full_name": "Иван",
                "phone_main": "+79991111111",
                "source": "other",
                "consent_personal_data": "true",
            },
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 403


async def test_master_sees_only_assigned_clients(
    override_main_db, master_user, admin_user, login, db_session
):
    a = Client(
        full_name="Свой", phone_main="+79991111111", source="other",
        consent_personal_data=True, assigned_master_id=master_user.id,
        created_by=admin_user.id,
    )
    b = Client(
        full_name="Чужой", phone_main="+79992222222", source="other",
        consent_personal_data=True, created_by=admin_user.id,
    )
    db_session.add_all([a, b])
    await db_session.commit()

    sid = await login(master_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/clients", cookies={"session_id": sid})
    assert r.status_code == 200
    assert "Свой" in r.text
    assert "Чужой" not in r.text


async def test_master_cannot_view_foreign_client(
    override_main_db, master_user, admin_user, login, db_session
):
    foreign = Client(
        full_name="Чужой", phone_main="+79992222222", source="other",
        consent_personal_data=True, created_by=admin_user.id,
    )
    db_session.add(foreign)
    await db_session.commit()
    await db_session.refresh(foreign)

    sid = await login(master_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get(f"/clients/{foreign.id}", cookies={"session_id": sid})
    assert r.status_code == 403


async def test_duplicate_phone_returns_409(
    override_main_db, admin_user, login, csrf_token
):
    sid = await login(admin_user)
    payload = {
        "csrf_token": csrf_token,
        "full_name": "Иван",
        "phone_main": "+79991234567",
        "source": "instagram",
        "consent_personal_data": "true",
    }
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r1 = await ac.post(
            "/clients",
            data=payload,
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
        r2 = await ac.post(
            "/clients",
            data={**payload, "full_name": "Другой"},
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r1.status_code == 303
    assert r2.status_code == 409
    assert "уже" in r2.text.lower()
