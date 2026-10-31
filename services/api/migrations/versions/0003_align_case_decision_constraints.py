"""align case decision constraints

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-31 04:35:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("case_decision", schema=None) as batch_op:
        batch_op.drop_constraint("ck_case_decision_decision", type_="check")
        batch_op.drop_constraint("ck_case_decision_state", type_="check")
        batch_op.create_check_constraint(
            "ck_case_decision_decision",
            "decision IN ('accept', 'return', 'hold', 'refer', 'reject')",
        )
        batch_op.create_check_constraint(
            "ck_case_decision_state",
            "state IN ('final', 'awaiting_approval', 'approved', 'sent_back')",
        )


def downgrade() -> None:
    with op.batch_alter_table("case_decision", schema=None) as batch_op:
        batch_op.drop_constraint("ck_case_decision_decision", type_="check")
        batch_op.drop_constraint("ck_case_decision_state", type_="check")
        batch_op.create_check_constraint(
            "ck_case_decision_decision",
            "decision IN ('accept', 'reject', 'refer')",
        )
        batch_op.create_check_constraint(
            "ck_case_decision_state",
            "state IN ('pending_approval', 'accepted', 'rejected', 'referred')",
        )
