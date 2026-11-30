"""site: profiles in DB, tender marks, search text, channel subscriptions

Revision ID: 0002_site
Revises: 0001_initial
Create Date: 2026-11-30
"""

import sqlalchemy as sa
from alembic import op

from tenders.db.base import JsonType

revision = "0002_site"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # filled on the next ingest run: upsert recomputes it for every tender
    op.add_column("tenders", sa.Column("search_text", sa.Text, nullable=False, server_default=""))

    op.create_table(
        "profiles",
        sa.Column("id", sa.String(100), primary_key=True),
        sa.Column("owner_id", sa.String(100)),
        sa.Column("data", JsonType, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rescored_at", sa.DateTime(timezone=True)),
        sa.Column("last_viewed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_profiles_owner_id", "profiles", ["owner_id"])

    op.create_table(
        "tender_marks",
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
        sa.Column("status", sa.String(20)),
        sa.Column("note", sa.Text, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tender_id", "profile_id", name="uq_marks_tender_profile"),
    )
    op.create_index("ix_tender_marks_profile_id", "tender_marks", ["profile_id"])

    # no real subscribers existed before the site: recreate with channel + target
    op.drop_table("notifications")
    op.drop_table("subscriptions")
    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("target", sa.String(320), nullable=False),
        sa.Column("profile_id", sa.String(100), nullable=False),
        sa.Column("confirmed", sa.Boolean, nullable=False),
        sa.Column("token", sa.String(64), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True)),
        sa.Column("confirm_sent_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("channel", "target", "profile_id", name="uq_subscriptions_target"),
    )
    op.create_index("ix_subscriptions_profile_id", "subscriptions", ["profile_id"])
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("channel", sa.String(20), nullable=False),
        sa.Column("target", sa.String(320), nullable=False),
        sa.Column(
            "tender_id",
            sa.String(200),
            sa.ForeignKey("tenders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("profile_id", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint(
            "channel", "target", "tender_id", "profile_id", name="uq_notifications_target"
        ),
    )
    op.create_index("ix_notifications_sent_at", "notifications", ["sent_at"])


def downgrade() -> None:
    op.drop_table("notifications")
    op.drop_table("subscriptions")
    op.drop_table("tender_marks")
    op.drop_table("profiles")
    with op.batch_alter_table("tenders") as batch:
        batch.drop_column("search_text")
    # restore the 0001 shapes of the outbox tables
    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("chat_id", sa.BigInteger, nullable=False),
        sa.Column("profile_id", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("chat_id", "profile_id", name="uq_subscriptions_chat"),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("chat_id", sa.BigInteger, nullable=False),
        sa.Column("tender_id", sa.String(200), sa.ForeignKey("tenders.id"), nullable=False),
        sa.Column("profile_id", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
    )
