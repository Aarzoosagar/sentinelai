"""persist generated report content for ephemeral filesystems

Revision ID: d6f4c1a9e2b7
Revises: b38b26953e61
Create Date: 2026-12-16 18:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d6f4c1a9e2b7"
down_revision: Union[str, Sequence[str], None] = "b38b26953e61"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("reports", sa.Column("content", sa.LargeBinary(), nullable=True))


def downgrade() -> None:
    op.drop_column("reports", "content")
