"""Pydantic-схемы для Appointment.

Жизненный цикл статусов: scheduled → in_progress → completed (или cancelled).
EXCLUDE constraint в БД защищает только активные слоты (scheduled, in_progress).
"""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Status = Literal["scheduled", "in_progress", "completed", "cancelled"]


class _EndAfterStartMixin(BaseModel):
    start_datetime: datetime
    end_datetime: datetime

    @model_validator(mode="after")
    def _end_after_start(self):
        if self.end_datetime <= self.start_datetime:
            raise ValueError("end_datetime must be after start_datetime")
        return self


class AppointmentCreateSchema(_EndAfterStartMixin):
    client_id: int = Field(ge=1)
    car_id: int = Field(ge=1)
    service_id: int = Field(ge=1)
    master_id: int = Field(ge=1)
    notes: str | None = None
    time_is_approximate: bool = False


class AppointmentRescheduleSchema(_EndAfterStartMixin):
    master_id: int = Field(ge=1)


class AppointmentCompleteSchema(BaseModel):
    actual_price: Decimal = Field(ge=0)
    notes: str | None = None


class AppointmentCancelSchema(BaseModel):
    reason: str = Field(min_length=1)
