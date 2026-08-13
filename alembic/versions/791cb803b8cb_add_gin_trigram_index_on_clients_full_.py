"""add gin trigram index on clients.full_name

Revision ID: 791cb803b8cb
Revises: 607bb2abfbb0
Create Date: 2026-04-27 06:36:29.283272

"""

from typing import Sequence, Union

from alembic import op


revision: str = "791cb803b8cb"
down_revision: Union[str, None] = "607bb2abfbb0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute(
        "CREATE INDEX ix_clients_fullname_trgm "
        "ON clients USING gin (full_name gin_trgm_ops)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_clients_fullname_trgm")
