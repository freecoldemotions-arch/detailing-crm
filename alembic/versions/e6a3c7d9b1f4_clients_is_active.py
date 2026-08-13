"""clients.is_active for soft-delete (archive)

Revision ID: e6a3c7d9b1f4
Revises: d8e9b2a4f1c5
Create Date: 2026-04-28 13:00:00.000000

Архивация клиентов вместо физического удаления:
- cars.client_id с ON DELETE CASCADE снёс бы машины, на которых уже есть
  appointments (что нарушит историю работ);
- soft-delete через is_active=false сохраняет данные и убирает клиента
  из активных списков.

См. план Phase 4 / Task 4.6.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "e6a3c7d9b1f4"
down_revision: Union[str, None] = "d8e9b2a4f1c5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # server_default='true' — для существующих строк выставится true.
    op.add_column(
        "clients",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.create_index(
        op.f("ix_clients_is_active"),
        "clients",
        ["is_active"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_clients_is_active"), table_name="clients")
    op.drop_column("clients", "is_active")
