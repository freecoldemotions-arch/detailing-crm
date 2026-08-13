"""Тесты AppointmentService — create, lifecycle, права."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from src.core.security import hash_password
from src.models.car import Car
from src.models.client import Client
from src.models.service import Service
from src.models.user import User
from src.schemas.appointment import (
    AppointmentCancelSchema,
    AppointmentCompleteSchema,
    AppointmentCreateSchema,
    AppointmentRescheduleSchema,
)
from src.services.appointment_service import (
    AppointmentForbidden,
    AppointmentService,
    IllegalStatusTransition,
    SlotConflict,
)


@pytest.fixture
async def fixture_data(db_session):
    admin = User(
        email="adm@x.ru", password_hash=hash_password("p" * 8),
        full_name="A", role="admin",
    )
    master = User(
        email="m@x.ru", password_hash=hash_password("p" * 8),
        full_name="M", role="master",
    )
    other_master = User(
        email="m2@x.ru", password_hash=hash_password("p" * 8),
        full_name="M2", role="master",
    )
    db_session.add_all([admin, master, other_master])
    await db_session.commit()
    for u in (admin, master, other_master):
        await db_session.refresh(u)

    client = Client(
        full_name="Иван", phone_main="+79991234567", source="other",
        consent_personal_data=True, created_by=admin.id,
    )
    db_session.add(client)
    await db_session.commit()
    await db_session.refresh(client)

    car = Car(client_id=client.id, brand="BMW", model="X5")
    svc = Service(
        name="Тонировка", price_from=Decimal("5000"), price_to=Decimal("15000")
    )
    db_session.add_all([car, svc])
    await db_session.commit()
    await db_session.refresh(car)
    await db_session.refresh(svc)

    return {
        "admin": admin,
        "master": master,
        "other_master": other_master,
        "client": client,
        "car": car,
        "service": svc,
    }


def _create_data(fx, **overrides):
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)
    data = dict(
        client_id=fx["client"].id,
        car_id=fx["car"].id,
        service_id=fx["service"].id,
        master_id=fx["master"].id,
        start_datetime=base,
        end_datetime=base + timedelta(hours=4),
    )
    data.update(overrides)
    return AppointmentCreateSchema(**data)


# ---- create ----


async def test_create_appointment_success(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    appt = await svc.create(_create_data(fx), created_by=fx["admin"].id)
    assert appt.status == "scheduled"
    assert appt.actual_price is None


async def test_create_overlapping_raises_conflict(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)

    await svc.create(_create_data(fx), created_by=fx["admin"].id)
    with pytest.raises(SlotConflict):
        await svc.create(
            _create_data(
                fx,
                start_datetime=base + timedelta(hours=2),
                end_datetime=base + timedelta(hours=5),
            ),
            created_by=fx["admin"].id,
        )


async def test_create_adjacent_slots_allowed(db_session, fixture_data):
    """[)-интервал: смежные слоты [10:00,12:00) + [12:00,14:00) не пересекаются."""
    fx = fixture_data
    svc = AppointmentService(db_session)
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)

    await svc.create(
        _create_data(
            fx, start_datetime=base, end_datetime=base + timedelta(hours=2)
        ),
        created_by=fx["admin"].id,
    )
    second = await svc.create(
        _create_data(
            fx,
            start_datetime=base + timedelta(hours=2),
            end_datetime=base + timedelta(hours=4),
        ),
        created_by=fx["admin"].id,
    )
    assert second.id is not None


async def test_create_overlap_with_other_master_allowed(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    await svc.create(_create_data(fx), created_by=fx["admin"].id)
    other = await svc.create(
        _create_data(fx, master_id=fx["other_master"].id),
        created_by=fx["admin"].id,
    )
    assert other.id is not None


# ---- lifecycle ----


async def test_start_then_complete(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    appt = await svc.create(_create_data(fx), created_by=fx["admin"].id)

    started = await svc.start(appt.id, fx["master"].id, is_admin=False)
    assert started.status == "in_progress"
    assert started.started_at is not None

    completed = await svc.complete(
        appt.id,
        AppointmentCompleteSchema(actual_price=Decimal("12000")),
        fx["master"].id,
        is_admin=False,
    )
    assert completed.status == "completed"
    assert completed.actual_price == Decimal("12000")
    assert completed.completed_at is not None


async def test_cannot_complete_without_start(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    appt = await svc.create(_create_data(fx), created_by=fx["admin"].id)

    with pytest.raises(IllegalStatusTransition):
        await svc.complete(
            appt.id,
            AppointmentCompleteSchema(actual_price=Decimal("12000")),
            fx["master"].id,
            is_admin=False,
        )


async def test_cannot_revert_completed(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    appt = await svc.create(_create_data(fx), created_by=fx["admin"].id)
    await svc.start(appt.id, fx["master"].id, is_admin=False)
    await svc.complete(
        appt.id,
        AppointmentCompleteSchema(actual_price=Decimal("12000")),
        fx["master"].id,
        is_admin=False,
    )

    with pytest.raises(IllegalStatusTransition):
        await svc.cancel(
            appt.id,
            AppointmentCancelSchema(reason="late"),
            fx["master"].id,
            is_admin=False,
        )


async def test_master_cannot_complete_others(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    appt = await svc.create(_create_data(fx), created_by=fx["admin"].id)
    await svc.start(appt.id, fx["master"].id, is_admin=False)

    with pytest.raises(AppointmentForbidden):
        await svc.complete(
            appt.id,
            AppointmentCompleteSchema(actual_price=Decimal("1")),
            fx["other_master"].id,
            is_admin=False,
        )


async def test_admin_can_complete_others(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    appt = await svc.create(_create_data(fx), created_by=fx["admin"].id)
    await svc.start(appt.id, fx["master"].id, is_admin=False)

    completed = await svc.complete(
        appt.id,
        AppointmentCompleteSchema(actual_price=Decimal("1")),
        fx["admin"].id,
        is_admin=True,
    )
    assert completed.status == "completed"


async def test_cancel_scheduled_ok(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    appt = await svc.create(_create_data(fx), created_by=fx["admin"].id)

    cancelled = await svc.cancel(
        appt.id,
        AppointmentCancelSchema(reason="клиент передумал"),
        fx["master"].id,
        is_admin=False,
    )
    assert cancelled.status == "cancelled"
    assert "передумал" in cancelled.cancel_reason


async def test_reschedule_only_from_scheduled(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    appt = await svc.create(_create_data(fx), created_by=fx["admin"].id)

    base = datetime(2026, 5, 5, 10, 0, tzinfo=timezone.utc)
    rescheduled = await svc.reschedule(
        appt.id,
        AppointmentRescheduleSchema(
            start_datetime=base,
            end_datetime=base + timedelta(hours=2),
            master_id=fx["master"].id,
        ),
        fx["master"].id,
        is_admin=False,
    )
    assert rescheduled.start_datetime == base

    await svc.start(appt.id, fx["master"].id, is_admin=False)
    with pytest.raises(IllegalStatusTransition):
        await svc.reschedule(
            appt.id,
            AppointmentRescheduleSchema(
                start_datetime=base + timedelta(days=1),
                end_datetime=base + timedelta(days=1, hours=2),
                master_id=fx["master"].id,
            ),
            fx["master"].id,
            is_admin=False,
        )


async def test_reschedule_to_busy_slot_raises_conflict(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)

    a = await svc.create(_create_data(fx), created_by=fx["admin"].id)
    b = await svc.create(
        _create_data(
            fx,
            start_datetime=base + timedelta(days=1),
            end_datetime=base + timedelta(days=1, hours=2),
        ),
        created_by=fx["admin"].id,
    )

    with pytest.raises(SlotConflict):
        await svc.reschedule(
            b.id,
            AppointmentRescheduleSchema(
                start_datetime=a.start_datetime + timedelta(hours=1),
                end_datetime=a.end_datetime,
                master_id=fx["master"].id,
            ),
            fx["master"].id,
            is_admin=False,
        )


# ---- queries ----


async def test_list_for_day_filters(db_session, fixture_data):
    fx = fixture_data
    svc = AppointmentService(db_session)
    base = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)

    a = await svc.create(_create_data(fx), created_by=fx["admin"].id)
    await svc.create(
        _create_data(
            fx,
            start_datetime=base + timedelta(days=2),
            end_datetime=base + timedelta(days=2, hours=2),
        ),
        created_by=fx["admin"].id,
    )

    items = await svc.list_for_day(base.date(), master_id=fx["master"].id)
    assert [i.id for i in items] == [a.id]
