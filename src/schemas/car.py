"""Pydantic-схемы для Car."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


class CarCreateSchema(BaseModel):
    client_id: int
    brand: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    year: int | None = Field(default=None, ge=1900)
    color: str | None = Field(default=None, max_length=50)
    plate_number: str | None = Field(default=None, max_length=20)
    vin: str | None = Field(default=None, min_length=17, max_length=17)
    notes: str | None = None

    @field_validator("year")
    @classmethod
    def _year_not_future(cls, v: int | None) -> int | None:
        if v is None:
            return v
        # CheckConstraint в БД пускает год + 1; повторяем здесь.
        max_year = datetime.now(timezone.utc).year + 1
        if v > max_year:
            raise ValueError(f"year must not exceed {max_year}")
        return v


CarUpdateSchema = CarCreateSchema
