
"""add devices

Revision ID: e5b2ebbfd863
Revises: 3bbeeccc3bad
Create Date: 2026-12-18 19:28:20.455787
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e5b2ebbfd863"
down_revision: Union[str, Sequence[str], None] = "3bbeeccc3bad"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "devices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("hostname", sa.String(length=255), nullable=False),
        sa.Column("operating_system", sa.String(length=128), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("last_seen", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        op.f("ix_devices_id"),
        "devices",
        ["id"],
        unique=False,
    )

    op.create_index(
        op.f("ix_devices_organization_id"),
        "devices",
        ["organization_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_devices_organization_id"),
        table_name="devices",
    )

    op.drop_index(
        op.f("ix_devices_id"),
        table_name="devices",
    )

    op.drop_table("devices")
