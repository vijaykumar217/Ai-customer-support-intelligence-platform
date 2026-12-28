
"""add resolution action retry tracking

Revision ID: 591b0ea5185d
Revises: 4d4710005cd8
Create Date: 2026-12-19 17:33:40.219508

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "591b0ea5185d"
down_revision: Union[str, Sequence[str], None] = "4d4710005cd8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "resolution_actions",
        sa.Column("retry_of_action_id", sa.Integer(), nullable=True),
    )

    op.create_index(
        "ix_resolution_actions_retry_of_action_id",
        "resolution_actions",
        ["retry_of_action_id"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_resolution_actions_retry_of_action_id",
        "resolution_actions",
        "resolution_actions",
        ["retry_of_action_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint(
        "fk_resolution_actions_retry_of_action_id",
        "resolution_actions",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_resolution_actions_retry_of_action_id",
        table_name="resolution_actions",
    )

    op.drop_column(
        "resolution_actions",
        "retry_of_action_id",
    )
