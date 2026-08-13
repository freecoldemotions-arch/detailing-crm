"""Pydantic-схемы для Service (каталог услуг)."""

from decimal import Decimal

from pydantic import BaseModel, Field, model_validator


class ServiceCreateSchema(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    price_from: Decimal = Field(ge=0)
    price_to: Decimal = Field(ge=0)
    duration_hours: Decimal | None = Field(default=None, ge=0)
    description: str | None = None

    @model_validator(mode="after")
    def _price_to_ge_from(self):
        if self.price_to < self.price_from:
            raise ValueError("price_to must be >= price_from")
        return self


ServiceUpdateSchema = ServiceCreateSchema
