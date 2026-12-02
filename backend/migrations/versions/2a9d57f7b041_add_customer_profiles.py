"""add persistent customer profile fields

Revision ID: 2a9d57f7b041
Revises: 7c1a4088a3c6
Create Date: 2026-12-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "2a9d57f7b041"
down_revision: Union[str, None] = "7c1a4088a3c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "customer_profiles",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("avatar", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("birthday", sa.String(length=10), nullable=False, server_default=""),
        sa.Column("address", sa.String(length=255), nullable=False, server_default=""),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"]),
        sa.PrimaryKeyConstraint("user_id"),
    )


def downgrade() -> None:
    op.drop_table("customer_profiles")
