from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.schemas.appointment import (
    AppointmentCancelSchema,
    AppointmentCompleteSchema,
    AppointmentCreateSchema,
    AppointmentRescheduleSchema,
)


_BASE = datetime(2026, 5, 3, 10, 0, tzinfo=timezone.utc)


def _create(**overrides):
    data = dict(
        client_id=1,
        car_id=1,
        service_id=1,
        master_id=1,
        start_datetime=_BASE,
        end_datetime=_BASE + timedelta(hours=2),
    )
    data.update(overrides)
    return AppointmentCreateSchema(**data)


def test_create_valid():
    s = _create()
    assert s.master_id == 1
    assert s.time_is_approximate is False


def test_end_must_be_after_start():
    with pytest.raises(ValidationError):
        _create(start_datetime=_BASE + timedelta(hours=1), end_datetime=_BASE)


def test_end_equal_to_start_rejected():
    with pytest.raises(ValidationError):
        _create(end_datetime=_BASE)


def test_reschedule_validates_end_after_start():
    with pytest.raises(ValidationError):
        AppointmentRescheduleSchema(
            start_datetime=_BASE + timedelta(hours=1),
            end_datetime=_BASE,
            master_id=1,
        )


def test_complete_requires_price():
    with pytest.raises(ValidationError):
        AppointmentCompleteSchema()  # type: ignore[call-arg]


def test_complete_negative_price_rejected():
    with pytest.raises(ValidationError):
        AppointmentCompleteSchema(actual_price=Decimal("-1"))


def test_complete_zero_price_allowed():
    # Промо/гарантия: цена может быть 0, но не отрицательной.
    s = AppointmentCompleteSchema(actual_price=Decimal("0"))
    assert s.actual_price == 0


def test_cancel_requires_reason():
    with pytest.raises(ValidationError):
        AppointmentCancelSchema(reason="")
