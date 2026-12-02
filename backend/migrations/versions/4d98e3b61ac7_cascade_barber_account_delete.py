"""cascade barber profile deletion from its user account

Revision ID: 4d98e3b61ac7
Revises: 2a9d57f7b041
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "4d98e3b61ac7"
down_revision: Union[str, None] = "2a9d57f7b041"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_FK_NAMING_CONVENTION = {
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
}


def _replace_foreign_key(
    table_name: str,
    column_name: str,
    referred_table: str,
    referred_column: str,
    ondelete: str | None,
    nullable: bool | None = None,
) -> None:
    bind = op.get_bind()
    existing = next(
        (
            foreign_key
            for foreign_key in sa.inspect(bind).get_foreign_keys(table_name)
            if foreign_key["constrained_columns"] == [column_name]
            and foreign_key["referred_table"] == referred_table
            and foreign_key["referred_columns"] == [referred_column]
        ),
        None,
    )
    constraint_name = f"fk_{table_name}_{column_name}_{referred_table}"

    with op.batch_alter_table(
        table_name,
        naming_convention=_FK_NAMING_CONVENTION,
    ) as batch_op:
        if existing:
            batch_op.drop_constraint(
                existing.get("name") or constraint_name,
                type_="foreignkey",
            )
        if nullable is not None:
            batch_op.alter_column(
                column_name,
                existing_type=sa.Integer(),
                nullable=nullable,
            )
        batch_op.create_foreign_key(
            constraint_name,
            referred_table,
            [column_name],
            [referred_column],
            ondelete=ondelete,
        )


def upgrade() -> None:
    _replace_foreign_key("barbers", "user_id", "users", "user_id", "CASCADE")
    _replace_foreign_key(
        "appointments",
        "barber_id",
        "barbers",
        "barber_id",
        "SET NULL",
        nullable=True,
    )
    _replace_foreign_key(
        "schedules",
        "barber_id",
        "barbers",
        "barber_id",
        "CASCADE",
    )
    _replace_foreign_key(
        "reviews",
        "barber_id",
        "barbers",
        "barber_id",
        "SET NULL",
        nullable=True,
    )


def downgrade() -> None:
    orphaned_history = op.get_bind().execute(
        sa.text(
            "SELECT "
            "(SELECT COUNT(*) FROM appointments WHERE barber_id IS NULL) + "
            "(SELECT COUNT(*) FROM reviews WHERE barber_id IS NULL)"
        )
    ).scalar_one()
    if orphaned_history:
        raise RuntimeError(
            "Cannot downgrade while appointments or reviews reference deleted barbers."
        )

    _replace_foreign_key(
        "reviews",
        "barber_id",
        "barbers",
        "barber_id",
        None,
        nullable=False,
    )
    _replace_foreign_key(
        "schedules",
        "barber_id",
        "barbers",
        "barber_id",
        None,
    )
    _replace_foreign_key(
        "appointments",
        "barber_id",
        "barbers",
        "barber_id",
        None,
        nullable=False,
    )
    _replace_foreign_key("barbers", "user_id", "users", "user_id", None)
