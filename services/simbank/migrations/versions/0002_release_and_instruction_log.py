"""release and instruction log tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-31 03:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "trusted_key",
        sa.Column("key_id", sa.String(length=64), nullable=False),
        sa.Column("owner", sa.String(length=64), nullable=False),
        sa.Column("public_key", sa.String(length=128), nullable=False),
        sa.Column("added_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key_id", name=op.f("pk_trusted_key")),
    )

    op.create_table(
        "used_nonce",
        sa.Column("nonce", sa.String(length=64), nullable=False),
        sa.Column("instruction_id", sa.String(length=64), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("nonce", name=op.f("pk_used_nonce")),
    )

    op.create_table(
        "instruction_log",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("instruction_id", sa.String(length=64), nullable=True),
        sa.Column("fd_number", sa.String(length=32), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("reply_json", sa.JSON(), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_instruction_log")),
    )
    with op.batch_alter_table("instruction_log", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_instruction_log_fd_number"), ["fd_number"], unique=False
        )


def downgrade() -> None:
    with op.batch_alter_table("instruction_log", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_instruction_log_fd_number"))

    op.drop_table("instruction_log")
    op.drop_table("used_nonce")
    op.drop_table("trusted_key")
