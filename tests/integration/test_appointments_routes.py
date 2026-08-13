"""Интеграционные тесты роутов /appointments."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.appointment import Appointment
from src.models.car import Car
from src.models.client import Client
from src.models.service import Service


@pytest.fixture
async def fixture_data(db_session, admin_user, master_user):
    client = Client(
        full_name="Иван", phone_main="+79991234567", source="other",
        consent_personal_data=True, assigned_master_id=master_user.id,
        created_by=admin_user.id,
    )
    db_session.add(client)
    await db_session.commit()
    await db_session.refresh(client)

    car = Car(client_id=client.id, brand="BMW", model="X5")
    svc = Service(name="Тонировка", price_from=Decimal("5000"), price_to=Decimal("15000"))
    db_session.add_all([car, svc])
    await db_session.commit()
    await db_session.refresh(car)
    await db_session.refresh(svc)

    return {"admin": admin_user, "master": master_user, "client": client, "car": car, "service": svc}


def _create_payload(fx, csrf_token: str) -> dict:
    base = datetime(2026, 5, 3, 10, 0)
    return {
        "csrf_token": csrf_token,
        "client_id": str(fx["client"].id),
        "car_id": str(fx["car"].id),
        "service_id": str(fx["service"].id),
        "master_id": str(fx["master"].id),
        "start_datetime": base.strftime("%Y-%m-%dT%H:%M"),
        "end_datetime": (base + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"),
    }


async def test_admin_creates_appointment(
    override_main_db, fixture_data, login, csrf_token
):
    sid = await login(fixture_data["admin"])
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/appointments",
            data=_create_payload(fixture_data, csrf_token),
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 303
    assert "/appointments/" in r.headers["location"]


async def test_overlapping_slot_returns_409(
    override_main_db, fixture_data, login, csrf_token
):
    sid = await login(fixture_data["admin"])
    payload = _create_payload(fixture_data, csrf_token)
    cookies = {"session_id": sid, "csrf_token": csrf_token}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r1 = await ac.post(
            "/appointments", data=payload, cookies=cookies, follow_redirects=False
        )
        r2 = await ac.post(
            "/appointments", data=payload, cookies=cookies, follow_redirects=False
        )
    assert r1.status_code == 303
    assert r2.status_code == 409
    assert "занят" in r2.text.lower()


async def test_master_sees_only_own_appointments(
    override_main_db, fixture_data, login, db_session
):
    fx = fixture_data
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)

    own = Appointment(
        client_id=fx["client"].id, car_id=fx["car"].id, service_id=fx["service"].id,
        master_id=fx["master"].id, start_datetime=base,
        end_datetime=base + timedelta(hours=2), status="scheduled",
        created_by=fx["admin"].id,
    )
    foreign = Appointment(
        client_id=fx["client"].id, car_id=fx["car"].id, service_id=fx["service"].id,
        master_id=fx["admin"].id,  # другой мастер
        start_datetime=base + timedelta(days=1),
        end_datetime=base + timedelta(days=1, hours=2), status="scheduled",
        created_by=fx["admin"].id,
    )
    db_session.add_all([own, foreign])
    await db_session.commit()
    await db_session.refresh(own)
    await db_session.refresh(foreign)

    sid = await login(fx["master"])
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get(f"/appointments/{foreign.id}", cookies={"session_id": sid})
    assert r.status_code == 403


async def test_master_does_not_see_price_in_list(
    override_main_db, fixture_data, login, db_session
):
    """Колонка 'Цена' видна только admin."""
    fx = fixture_data
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    appt = Appointment(
        client_id=fx["client"].id, car_id=fx["car"].id, service_id=fx["service"].id,
        master_id=fx["master"].id, start_datetime=base,
        end_datetime=base + timedelta(hours=2), status="completed",
        actual_price=Decimal("13456.78"), completed_at=base + timedelta(hours=2),
        created_by=fx["admin"].id,
    )
    db_session.add(appt)
    await db_session.commit()

    sid_master = await login(fx["master"])
    sid_admin = await login(fx["admin"])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        rm = await ac.get("/appointments", cookies={"session_id": sid_master})
        ra = await ac.get("/appointments", cookies={"session_id": sid_admin})

    assert rm.status_code == 200
    assert ra.status_code == 200
    assert "13456" not in rm.text  # master не видит цены
    assert "13456" in ra.text       # admin видит


async def test_lifecycle_via_routes(
    override_main_db, fixture_data, login, csrf_token, db_session
):
    fx = fixture_data
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    appt = Appointment(
        client_id=fx["client"].id, car_id=fx["car"].id, service_id=fx["service"].id,
        master_id=fx["master"].id, start_datetime=base,
        end_datetime=base + timedelta(hours=2), status="scheduled",
        created_by=fx["admin"].id,
    )
    db_session.add(appt)
    await db_session.commit()
    await db_session.refresh(appt)

    sid = await login(fx["master"])
    cookies = {"session_id": sid, "csrf_token": csrf_token}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r1 = await ac.post(
            f"/appointments/{appt.id}/start",
            data={"csrf_token": csrf_token}, cookies=cookies, follow_redirects=False,
        )
        r2 = await ac.post(
            f"/appointments/{appt.id}/complete",
            data={"csrf_token": csrf_token, "actual_price": "12000"},
            cookies=cookies, follow_redirects=False,
        )
    assert r1.status_code == 303
    assert r2.status_code == 303

    await db_session.refresh(appt)
    assert appt.status == "completed"
    assert appt.actual_price == Decimal("12000")


async def test_calendar_renders(
    override_main_db, fixture_data, login
):
    sid = await login(fixture_data["admin"])
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get(
            "/appointments/view/calendar?date_str=2026-05-03&view=day",
            cookies={"session_id": sid},
        )
    assert r.status_code == 200
    assert "Расписание" in r.text


async def test_master_cannot_access_import(
    override_main_db, fixture_data, login
):
    sid = await login(fixture_data["master"])
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/appointments/import", cookies={"session_id": sid})
    assert r.status_code == 403


async def test_admin_imports_history(
    override_main_db, fixture_data, login, csrf_token
):
    fx = fixture_data
    sid = await login(fx["admin"])
    csv = (
        "client_id,car_id,service_id,master_id,service_date,actual_price,notes\n"
        f"{fx['client'].id},{fx['car'].id},{fx['service'].id},{fx['master'].id},2025-12-15,8500,\n"
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/appointments/import",
            data={"csrf_token": csrf_token, "csv_text": csv},
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 200
    assert "Импортировано 1" in r.text
