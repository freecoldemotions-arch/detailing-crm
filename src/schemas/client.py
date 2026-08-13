"""Pydantic-схемы для Client.

Источник правды по разрешённым значениям source/consent_source — CheckConstraint
в src/models/client.py. Эти Literal-типы должны идти в ногу с миграцией.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

Source = Literal["instagram", "referral", "maps", "website", "walk_in", "other"]
ConsentSource = Literal["paper", "digital", "verbal"]

# E.164-подобный формат, не строгий: + (опционально) и 10-15 цифр.
_PHONE_RE = r"^\+?\d{10,15}$"


class ClientCreateSchema(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    phone_main: str = Field(pattern=_PHONE_RE)
    phone_extra: str | None = Field(default=None, pattern=_PHONE_RE)
    email: EmailStr | None = None
    source: Source
    assigned_master_id: int | None = None
    notes: str | None = None
    consent_personal_data: bool
    consent_date: date | None = None
    consent_source: ConsentSource | None = None

    @field_validator("full_name")
    @classmethod
    def _strip_full_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("full_name must be at least 2 chars after trim")
        return v


# Update пока совпадает с Create. Когда понадобится частичный PATCH — отдельная схема.
ClientUpdateSchema = ClientCreateSchema
