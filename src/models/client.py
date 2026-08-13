from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class Client(Base):
    __tablename__ = "clients"
    __table_args__ = (
        CheckConstraint(
            "source IN ('instagram','referral','maps','website','walk_in','other')",
            name="clients_source_check",
        ),
        CheckConstraint(
            "consent_source IS NULL OR consent_source IN ('paper','digital','verbal')",
            name="clients_consent_source_check",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone_main: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    phone_extra: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    assigned_master_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    consent_personal_data: Mapped[bool] = mapped_column(Boolean, nullable=False)
    consent_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    consent_source: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # Архивация: списки по умолчанию фильтруют is_active=True. Физическое
    # удаление клиента запрещено (cars CASCADE-снесёт машины с appointments).
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    # SET NULL: при удалении пользователя клиент остаётся,
    # но автор записи обнуляется.
    created_by: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
