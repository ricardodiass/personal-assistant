"""create tasks table

Revision ID: 0b7ffac8a4ec
Revises:
Create Date: 2026-10-09 18:32:37.965027
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0b7ffac8a4ec"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("completed", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("tasks")
