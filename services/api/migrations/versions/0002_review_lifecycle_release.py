"""review, lifecycle, settings, test lab and release expansion

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-31 03:25:00.000000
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
        "setting",
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("value_json", sa.JSON(), nullable=False),
        sa.Column("updated_by", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["updated_by"], ["user.id"], name=op.f("fk_setting_updated_by_user")
        ),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_setting")),
    )

    op.create_table(
        "lab_run",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("started_by", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("suites_json", sa.JSON(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'done', 'failed')", name=op.f("ck_lab_run_status")
        ),
        sa.ForeignKeyConstraint(
            ["started_by"], ["user.id"], name=op.f("fk_lab_run_started_by_user")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lab_run")),
    )

    op.create_table(
        "case_decision",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(length=16), nullable=True),
        sa.Column("state", sa.String(length=32), nullable=False),
        sa.Column("decided_by", sa.Integer(), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_by", sa.Integer(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approver_reason", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "decision IN ('accept', 'return', 'hold', 'refer', 'reject')",
            name=op.f("ck_case_decision_decision"),
        ),
        sa.CheckConstraint(
            "state IN ('final', 'awaiting_approval', 'approved', 'sent_back')",
            name=op.f("ck_case_decision_state"),
        ),
        sa.CheckConstraint(
            "approved_by IS NULL OR approved_by <> decided_by",
            name=op.f("ck_case_decision_checker_not_maker"),
        ),
        sa.ForeignKeyConstraint(
            ["approved_by"], ["user.id"], name=op.f("fk_case_decision_approved_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["decided_by"], ["user.id"], name=op.f("fk_case_decision_decided_by_user")
        ),
        sa.ForeignKeyConstraint(
            ["instrument_id"],
            ["instrument.id"],
            name=op.f("fk_case_decision_instrument_id_instrument"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_case_decision")),
    )
    with op.batch_alter_table("case_decision", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_case_decision_instrument_id"), ["instrument_id"], unique=False
        )

    op.create_table(
        "case_note",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("instrument_id", sa.Integer(), nullable=False),
        sa.Column("author_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["author_id"], ["user.id"], name=op.f("fk_case_note_author_id_user")
        ),
        sa.ForeignKeyConstraint(
            ["instrument_id"], ["instrument.id"], name=op.f("fk_case_note_instrument_id_instrument")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_case_note")),
    )
    with op.batch_alter_table("case_note", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_case_note_instrument_id"), ["instrument_id"], unique=False
        )

    with op.batch_alter_table("alert", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("severity", sa.String(length=16), nullable=False, server_default="medium")
        )
        batch_op.add_column(sa.Column("message", sa.Text(), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("acked_by", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("acked_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_foreign_key(
            batch_op.f("fk_alert_acked_by_user"), "user", ["acked_by"], ["id"]
        )
        batch_op.create_index("uq_alert_instrument_kind", ["instrument_id", "kind"], unique=True)

    with op.batch_alter_table("bank_confirmation", schema=None) as batch_op:
        batch_op.add_column(sa.Column("channel", sa.String(length=32), nullable=True))

    with op.batch_alter_table("clearance", schema=None) as batch_op:
        batch_op.create_index("uq_clearance_case_unit", ["release_case_id", "unit"], unique=True)

    with op.batch_alter_table("instrument", schema=None) as batch_op:
        batch_op.add_column(sa.Column("review_priority", sa.String(length=16), nullable=True))
        batch_op.add_column(
            sa.Column("priority_reasons", sa.JSON(), nullable=False, server_default="[]")
        )
        batch_op.add_column(sa.Column("review_wait", sa.String(length=16), nullable=True))
        batch_op.create_index(
            batch_op.f("ix_instrument_review_priority"), ["review_priority"], unique=False
        )

    with op.batch_alter_table("release_case", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("declarations", sa.JSON(), nullable=False, server_default="{}")
        )
        batch_op.add_column(
            sa.Column("precheck_json", sa.JSON(), nullable=False, server_default="[]")
        )
        batch_op.add_column(sa.Column("requested_by", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("clearance_hash", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("instruction_json", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("ack_json", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("refusal_reason", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_foreign_key(
            batch_op.f("fk_release_case_requested_by_user"), "user", ["requested_by"], ["id"]
        )


def downgrade() -> None:
    with op.batch_alter_table("release_case", schema=None) as batch_op:
        batch_op.drop_constraint(
            batch_op.f("fk_release_case_requested_by_user"), type_="foreignkey"
        )
        batch_op.drop_column("closed_at")
        batch_op.drop_column("refusal_reason")
        batch_op.drop_column("ack_json")
        batch_op.drop_column("instruction_json")
        batch_op.drop_column("clearance_hash")
        batch_op.drop_column("approved_at")
        batch_op.drop_column("requested_by")
        batch_op.drop_column("precheck_json")
        batch_op.drop_column("declarations")

    with op.batch_alter_table("instrument", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_instrument_review_priority"))
        batch_op.drop_column("review_wait")
        batch_op.drop_column("priority_reasons")
        batch_op.drop_column("review_priority")

    with op.batch_alter_table("clearance", schema=None) as batch_op:
        batch_op.drop_index("uq_clearance_case_unit")

    with op.batch_alter_table("bank_confirmation", schema=None) as batch_op:
        batch_op.drop_column("channel")

    with op.batch_alter_table("alert", schema=None) as batch_op:
        batch_op.drop_index("uq_alert_instrument_kind")
        batch_op.drop_constraint(batch_op.f("fk_alert_acked_by_user"), type_="foreignkey")
        batch_op.drop_column("acked_at")
        batch_op.drop_column("acked_by")
        batch_op.drop_column("message")
        batch_op.drop_column("severity")

    with op.batch_alter_table("case_note", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_case_note_instrument_id"))
    op.drop_table("case_note")

    with op.batch_alter_table("case_decision", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_case_decision_instrument_id"))
    op.drop_table("case_decision")

    op.drop_table("lab_run")
    op.drop_table("setting")
