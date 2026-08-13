"""enable btree_gist extension

Revision ID: 24fea3e14026
Revises: f9aca098c512
Create Date: 2026-04-27 04:47:02.656924

"""

from typing import Sequence, Union

from alembic import op


revision: str = "24fea3e14026"
down_revision: Union[str, None] = "f9aca098c512"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS btree_gist")
