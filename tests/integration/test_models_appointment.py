from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from src.models.appointment import Appointment
from src.models.car import Car
from src.models.client import Client
from src.models.service import Service
from src.models.user import User


@pytest.fixture
async def fixture_data(db_session):
    admin = User(email="a@b.ru", password_hash="h", full_name="A", role="admin")
    master = User(email="m@b.ru", password_hash="h", full_name="M", role="master")
    db_session.add_all([admin, master])
    await db_session.flush()
    cl = Client(
        full_name="X",
        phone_main="+79990000001",
        source="other",
        consent_personal_data=True,
        created_by=admin.id,
    )
    db_session.add(cl)
    await db_session.flush()
    car = Car(client_id=cl.id, brand="Toyota", model="Camry")
    svc = Service(name="Wrap", price_from=10000, price_to=15000)
    db_session.add_all([car, svc])
    await db_session.flush()
    return {"admin": admin, "master": master, "client": cl, "car": car, "service": svc}


def _appt(data, start, end, status="scheduled"):
    return Appointment(
        client_id=data["client"].id,
        car_id=data["car"].id,
        service_id=data["service"].id,
        master_id=data["master"].id,
        start_datetime=start,
        end_datetime=end,
        status=status,
        created_by=data["admin"].id,
    )


async def test_overlap_same_master_rejected(db_session, fixture_data):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    db_session.add(_appt(fixture_data, base, base + timedelta(hours=4)))
    await db_session.commit()

    db_session.add(
        _appt(fixture_data, base + timedelta(hours=2), base + timedelta(hours=5))
    )
    with pytest.raises(IntegrityError):
        await db_session.commit()


async def test_overlap_different_masters_allowed(db_session, fixture_data):
    other = User(email="m2@b.ru", password_hash="h", full_name="M2", role="master")
    db_session.add(other)
    await db_session.flush()

    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    a1 = _appt(fixture_data, base, base + timedelta(hours=4))
    a2 = _appt(fixture_data, base, base + timedelta(hours=4))
    a2.master_id = other.id
    db_session.add_all([a1, a2])
    await db_session.commit()  # должно пройти


async def test_overlap_with_completed_allowed(db_session, fixture_data):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    completed = _appt(fixture_data, base, base + timedelta(hours=4), status="completed")
    completed.actual_price = 15000
    completed.completed_at = base + timedelta(hours=4)
    db_session.add(completed)
    await db_session.commit()

    db_session.add(
        _appt(fixture_data, base + timedelta(hours=2), base + timedelta(hours=5))
    )
    await db_session.commit()  # завершённая не блокирует


async def test_end_must_be_after_start(db_session, fixture_data):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    db_session.add(_appt(fixture_data, base + timedelta(hours=1), base))
    with pytest.raises(IntegrityError):
        await db_session.commit()
