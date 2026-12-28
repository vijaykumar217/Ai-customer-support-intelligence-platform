"""prevent duplicate active resolution actions

Revision ID: 3ded215b2b10
Revises: dcdf8d40c018
Create Date: 2026-12-22 19:39:13.512814

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3ded215b2b10'
down_revision: Union[str, Sequence[str], None] = 'dcdf8d40c018'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_resolution_actions_active_ticket_type_input",
        "resolution_actions",
        ["ticket_id", "action_type", "input_data"],
        unique=True,
        postgresql_where=sa.text(
            "status IN ('proposed', 'pending_approval', 'approved')"
        ),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_resolution_actions_active_ticket_type_input",
        table_name="resolution_actions",
    )
