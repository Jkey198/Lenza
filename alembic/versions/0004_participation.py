"""participation support: plan progress, letter draft, outcome and feedback

Revision ID: 0004_participation
Revises: 0003_platforms
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op

from tenders.db.base import JsonType

revision = "0004_participation"
down_revision = "0003_platforms"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "participation_plans",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "tender_id",
            sa.String(200),
            sa.ForeignKey("tenders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "profile_id",
            sa.String(100),
            sa.ForeignKey("profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("done", JsonType, nullable=False),
        sa.Column("letter", sa.Text),
        sa.Column("outcome", sa.String(20)),
        sa.Column("feedback", sa.Text, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tender_id", "profile_id", name="uq_participation_tender_profile"),
    )
    op.create_index("ix_participation_plans_profile_id", "participation_plans", ["profile_id"])


def downgrade() -> None:
    op.drop_table("participation_plans")
