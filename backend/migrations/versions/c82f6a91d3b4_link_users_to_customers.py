
"""link customer users to customer profiles

Revision ID: c82f6a91d3b4
Revises: a71c9e2f4b60
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c82f6a91d3b4"
down_revision: Union[str, Sequence[str], None] = "a71c9e2f4b60"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("customer_id", sa.Integer(), nullable=True),
    )

    op.create_foreign_key(
        "fk_users_customer_id_customers",
        "users",
        "customers",
        ["customer_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # Create missing customer profiles for existing customer accounts.
    op.execute(
        sa.text(
            """
            INSERT INTO customers (
                name,
                email,
                phone,
                is_active,
                created_at,
                updated_at
            )
            SELECT
                u.full_name,
                u.email,
                NULL,
                TRUE,
                NOW(),
                NOW()
            FROM users AS u
            WHERE u.role = 'customer'
              AND NOT EXISTS (
                  SELECT 1
                  FROM customers AS c
                  WHERE LOWER(c.email) = LOWER(u.email)
              )
            ON CONFLICT (email) DO NOTHING
            """
        )
    )

    # Link existing customer accounts using their email addresses.
    op.execute(
        sa.text(
            """
            UPDATE users AS u
            SET customer_id = c.id
            FROM customers AS c
            WHERE u.role = 'customer'
              AND LOWER(u.email) = LOWER(c.email)
            """
        )
    )

    op.create_index(
        "ix_users_customer_id",
        "users",
        ["customer_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_users_customer_id", table_name="users")

    op.drop_constraint(
        "fk_users_customer_id_customers",
        "users",
        type_="foreignkey",
    )

    op.drop_column("users", "customer_id")
