"""index appointments.car_id

Revision ID: d8e9b2a4f1c5
Revises: c4f7a1d8e2b3
Create Date: 2026-04-28 12:35:00.000000

При выборке "история работ по машине" (SELECT * FROM appointments WHERE car_id=?)
без индекса PostgreSQL делает seq scan. client_id уже индексирован, car_id — нет.

См. BUGS.md, important перед Phase 2.
"""

from typing import Sequence, Union

from alembic import op


revision: str = "d8e9b2a4f1c5"
down_revision: Union[str, None] = "c4f7a1d8e2b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        op.f("ix_appointments_car_id"),
        "appointments",
        ["car_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_appointments_car_id"), table_name="appointments")
