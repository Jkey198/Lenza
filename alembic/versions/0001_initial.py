"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-28
"""

import sqlalchemy as sa
from alembic import op

from tenders.db.base import JsonType

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        # pgvector for semantic prefilter (embeddings come after MVP)
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "tenders",
        sa.Column("id", sa.String(200), primary_key=True),
        sa.Column("source", sa.String(50), nullable=False),
        sa.Column("number", sa.String(100), nullable=False),
        sa.Column("law", sa.String(20), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("customer", sa.Text, nullable=False),
        sa.Column("region_code", sa.String(10)),
        sa.Column("region_name", sa.String(200)),
        sa.Column("okpd2", JsonType, nullable=False),
        sa.Column("nmck", sa.Numeric(18, 2)),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("method", sa.String(200), nullable=False),
        sa.Column("bid_security_percent", sa.Float),
        sa.Column("contract_security_percent", sa.Float),
        sa.Column("url", sa.Text),
        sa.Column("documents", JsonType, nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("synthetic", sa.Boolean, nullable=False),
        sa.Column("raw", JsonType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("source", "number", name="uq_tenders_source_number"),
    )
    op.create_index("ix_tenders_deadline_at", "tenders", ["deadline_at"])

    op.create_table(
        "scores",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "tender_id",
            sa.String(200),
            sa.ForeignKey("tenders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("profile_id", sa.String(100), nullable=False),
        sa.Column("profile_hash", sa.String(64), nullable=False),
        sa.Column("prompt_version", sa.String(50), nullable=False),
        sa.Column("prefilter_passed", sa.Boolean, nullable=False),
        sa.Column("prefilter", JsonType, nullable=False),
        sa.Column("score", sa.Integer),
        sa.Column("reasons", JsonType, nullable=False),
        sa.Column("red_flags", JsonType, nullable=False),
        sa.Column("provider", sa.String(50)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tender_id", "profile_id", name="uq_scores_tender_profile"),
    )
    op.create_index("ix_scores_profile_id", "scores", ["profile_id"])

    op.create_table(
        "summaries",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "tender_id",
            sa.String(200),
            sa.ForeignKey("tenders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("prompt_version", sa.String(50), nullable=False),
        sa.Column("data", JsonType, nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tender_id", "prompt_version", name="uq_summaries_tender_prompt"),
    )

    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("chat_id", sa.BigInteger, nullable=False),
        sa.Column("profile_id", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("chat_id", "profile_id", name="uq_subscriptions_chat"),
    )
    op.create_index("ix_subscriptions_chat_id", "subscriptions", ["chat_id"])
    op.create_index("ix_subscriptions_profile_id", "subscriptions", ["profile_id"])

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("chat_id", sa.BigInteger, nullable=False),
        sa.Column(
            "tender_id",
            sa.String(200),
            sa.ForeignKey("tenders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("profile_id", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("chat_id", "tender_id", "profile_id", name="uq_notifications_target"),
    )
    op.create_index("ix_notifications_sent_at", "notifications", ["sent_at"])


def downgrade() -> None:
    for table in ("notifications", "subscriptions", "summaries", "scores", "tenders"):
        op.drop_table(table)
