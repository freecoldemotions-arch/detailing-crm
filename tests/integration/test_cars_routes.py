"""Тесты роутов машин."""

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
async def client_obj(db_session, admin_user):
    c = Client(
        full_name="Иван",
        phone_main="+79991234567",
        source="other",
        consent_personal_data=True,
        created_by=admin_user.id,
    )
    db_session.add(c)
    await db_session.commit()
    await db_session.refresh(c)
    return c


async def test_admin_can_create_car(
    override_main_db, admin_user, client_obj, login, csrf_token
):
    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            f"/clients/{client_obj.id}/cars",
            data={
                "csrf_token": csrf_token,
                "brand": "BMW",
                "model": "X5",
                "year": "2020",
                "color": "чёрный",
            },
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 303


async def test_delete_car_with_appointments_blocked(
    override_main_db, admin_user, client_obj, login, csrf_token, db_session
):
    car = Car(client_id=client_obj.id, brand="BMW", model="X5")
    svc = Service(name="Тонировка", price_from=Decimal("5000"), price_to=Decimal("8000"))
    db_session.add_all([car, svc])
    await db_session.commit()
    await db_session.refresh(car)
    await db_session.refresh(svc)

    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    appt = Appointment(
        client_id=client_obj.id,
        car_id=car.id,
        service_id=svc.id,
        master_id=admin_user.id,
        start_datetime=base,
        end_datetime=base + timedelta(hours=2),
        status="scheduled",
        created_by=admin_user.id,
    )
    db_session.add(appt)
    await db_session.commit()

    sid = await login(admin_user)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            f"/cars/{car.id}/delete",
            data={"csrf_token": csrf_token},
            cookies={"session_id": sid, "csrf_token": csrf_token},
            follow_redirects=False,
        )
    assert r.status_code == 409
    assert "записей" in r.text or "запис" in r.text
