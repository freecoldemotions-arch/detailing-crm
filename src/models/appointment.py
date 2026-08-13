from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base

# SQL-предикат активных статусов записи. Используется в частичном индексе
# ix_appointments_active_status и в EXCLUDE-констрейнте no_master_overlap
# чтобы исключить дрейф между двумя местами.
_ACTIVE_STATUSES_SQL = "status IN ('scheduled', 'in_progress')"


class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled','in_progress','completed','cancelled')",
            name="appointments_status_check",
        ),
        CheckConstraint(
            "end_datetime > start_datetime", name="appointments_end_after_start"
        ),
        CheckConstraint(
            "actual_price IS NULL OR actual_price >= 0",
            name="appointments_price_nonneg",
        ),
        CheckConstraint(
            "(status != 'completed') OR (actual_price IS NOT NULL)",
            name="appointments_completed_has_price",
        ),
        Index(
            "ix_appointments_master_start",
            "master_id",
            "start_datetime",
        ),
        Index(
            "ix_appointments_active_status",
            "status",
            postgresql_where=_ACTIVE_STATUSES_SQL,
        ),
        # EXCLUDE constraint: запрет пересекающихся записей одного мастера
        # для активных статусов (scheduled, in_progress). Требует btree_gist.
        # Также продублирован в миграции 811b2f80f99a — Alembic не умеет
        # автогенерить EXCLUDE, но в metadata нужен чтобы create_all
        # (фикстуры тестов) тоже его создавал.
        ExcludeConstraint(
            ("master_id", "="),
            (text("tstzrange(start_datetime, end_datetime, '[)')"), "&&"),
            name="no_master_overlap",
            using="gist",
            where=text(_ACTIVE_STATUSES_SQL),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clients.id"), nullable=False, index=True
    )
    car_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("cars.id"), nullable=False, index=True
    )
    service_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("services.id"), nullable=False
    )
    master_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    start_datetime: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    end_datetime: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="scheduled")
    actual_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cancel_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    time_is_approximate: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    # SET NULL: при удалении пользователя запись остаётся,
    # но автор обнуляется (исторический след сохраняется).
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
