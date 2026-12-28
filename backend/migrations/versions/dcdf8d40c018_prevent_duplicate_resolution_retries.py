"""prevent duplicate resolution retries

Revision ID: dcdf8d40c018
Revises: 591b0ea5185d
Create Date: 2026-12-20
"""

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op


revision: str = "dcdf8d40c018"
down_revision: Union[str, None] = "591b0ea5185d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_resolution_actions_retry_of_action_id",
        "resolution_actions",
        ["retry_of_action_id"],
        unique=True,
        postgresql_where=sa.text(
            "retry_of_action_id IS NOT NULL"
        ),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_resolution_actions_retry_of_action_id",
        table_name="resolution_actions",
    )
