"""add ondelete policies to user FKs

Revision ID: c4f7a1d8e2b3
Revises: 791cb803b8cb
Create Date: 2026-04-28 12:30:00.000000

Политика удаления пользователя:
- appointments.master_id        → RESTRICT  (нельзя удалить мастера со слотами)
- appointments.created_by       → SET NULL  + nullable=True (исторический след)
- clients.assigned_master_id    → SET NULL  (мастер уволился — клиент остаётся)
- clients.created_by            → SET NULL  + nullable=True (исторический след)

См. BUGS.md, блокер №3 перед Phase 2.
"""

from typing import Sequence, Union

from alembic import op


revision: str = "c4f7a1d8e2b3"
down_revision: Union[str, None] = "791cb803b8cb"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # appointments.master_id → RESTRICT
    op.drop_constraint(
        "appointments_master_id_fkey", "appointments", type_="foreignkey"
    )
    op.create_foreign_key(
        "appointments_master_id_fkey",
        "appointments",
        "users",
        ["master_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    # appointments.created_by → SET NULL (требует nullable=True)
    op.drop_constraint(
        "appointments_created_by_fkey", "appointments", type_="foreignkey"
    )
    op.alter_column("appointments", "created_by", nullable=True)
    op.create_foreign_key(
        "appointments_created_by_fkey",
        "appointments",
        "users",
        ["created_by"],
        ["id"],
        ondelete="SET NULL",
    )

    # clients.assigned_master_id → SET NULL (уже nullable=True)
    op.drop_constraint(
        "clients_assigned_master_id_fkey", "clients", type_="foreignkey"
    )
    op.create_foreign_key(
        "clients_assigned_master_id_fkey",
        "clients",
        "users",
        ["assigned_master_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # clients.created_by → SET NULL (требует nullable=True)
    op.drop_constraint("clients_created_by_fkey", "clients", type_="foreignkey")
    op.alter_column("clients", "created_by", nullable=True)
    op.create_foreign_key(
        "clients_created_by_fkey",
        "clients",
        "users",
        ["created_by"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    # clients.created_by ← NO ACTION
    op.drop_constraint("clients_created_by_fkey", "clients", type_="foreignkey")
    op.alter_column("clients", "created_by", nullable=False)
    op.create_foreign_key(
        "clients_created_by_fkey", "clients", "users", ["created_by"], ["id"]
    )

    # clients.assigned_master_id ← NO ACTION
    op.drop_constraint(
        "clients_assigned_master_id_fkey", "clients", type_="foreignkey"
    )
    op.create_foreign_key(
        "clients_assigned_master_id_fkey",
        "clients",
        "users",
        ["assigned_master_id"],
        ["id"],
    )

    # appointments.created_by ← NO ACTION
    op.drop_constraint(
        "appointments_created_by_fkey", "appointments", type_="foreignkey"
    )
    op.alter_column("appointments", "created_by", nullable=False)
    op.create_foreign_key(
        "appointments_created_by_fkey",
        "appointments",
        "users",
        ["created_by"],
        ["id"],
    )

    # appointments.master_id ← NO ACTION
    op.drop_constraint(
        "appointments_master_id_fkey", "appointments", type_="foreignkey"
    )
    op.create_foreign_key(
        "appointments_master_id_fkey",
        "appointments",
        "users",
        ["master_id"],
        ["id"],
    )
