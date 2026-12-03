
"""add organization ownership to metrics and alerts

Revision ID: 3bbeeccc3bad
Revises: 74399c4aa792
Create Date: 2026-12-01 16:49:05.394640

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "3bbeeccc3bad"
down_revision: Union[str, Sequence[str], None] = "74399c4aa792"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("metrics") as batch_op:
        batch_op.add_column(
            sa.Column("organization_id", sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_metrics_organization_id_organizations",
            "organizations",
            ["organization_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_index(
            "ix_metrics_organization_id",
            ["organization_id"],
            unique=False,
        )

    with op.batch_alter_table("alerts") as batch_op:
        batch_op.add_column(
            sa.Column("organization_id", sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_alerts_organization_id_organizations",
            "organizations",
            ["organization_id"],
            ["id"],
            ondelete="CASCADE",
        )
        batch_op.create_index(
            "ix_alerts_organization_id",
            ["organization_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("alerts") as batch_op:
        batch_op.drop_index("ix_alerts_organization_id")
        batch_op.drop_constraint(
            "fk_alerts_organization_id_organizations",
            type_="foreignkey",
        )
        batch_op.drop_column("organization_id")

    with op.batch_alter_table("metrics") as batch_op:
        batch_op.drop_index("ix_metrics_organization_id")
        batch_op.drop_constraint(
            "fk_metrics_organization_id_organizations",
            type_="foreignkey",
        )
        batch_op.drop_column("organization_id")
