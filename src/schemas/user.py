"""Pydantic-схемы для User."""

from typing import Literal

from pydantic import BaseModel, EmailStr, Field

Role = Literal["admin", "master"]
_PHONE_RE = r"^\+?\d{10,15}$"


class UserCreateSchema(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    role: Role
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = Field(default=None, pattern=_PHONE_RE)


class UserRoleSchema(BaseModel):
    role: Role


class UserBlockSchema(BaseModel):
    is_active: bool
