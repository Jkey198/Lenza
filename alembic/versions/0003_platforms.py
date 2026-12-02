"""platforms and explainable matching: tender platform/category/extra, profile sources,
score verdict/details, viewed marks, optional deadline

Revision ID: 0003_platforms
Revises: 0002_site
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op

from tenders.db.base import JsonType

revision = "0003_platforms"
down_revision = "0002_site"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("tenders") as batch:
        batch.add_column(sa.Column("platform", sa.String(50), nullable=False, server_default=""))
        batch.add_column(sa.Column("category", sa.String(100), nullable=False, server_default=""))
        batch.add_column(sa.Column("remote", sa.Boolean))
        batch.add_column(sa.Column("extra", JsonType, nullable=False, server_default="{}"))
        # some platforms publish tenders without an application deadline
        batch.alter_column("deadline_at", existing_type=sa.DateTime(timezone=True), nullable=True)
        batch.create_index("ix_tenders_platform", ["platform"])

    with op.batch_alter_table("profiles") as batch:
        batch.add_column(sa.Column("sources", JsonType, nullable=False, server_default="[]"))

    with op.batch_alter_table("scores") as batch:
        batch.add_column(sa.Column("verdict", sa.String(10)))
        batch.add_column(sa.Column("details", JsonType, nullable=False, server_default="{}"))
        batch.create_index("ix_scores_verdict", ["verdict"])

    with op.batch_alter_table("tender_marks") as batch:
        batch.add_column(sa.Column("viewed_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    with op.batch_alter_table("tender_marks") as batch:
        batch.drop_column("viewed_at")
    with op.batch_alter_table("scores") as batch:
        batch.drop_index("ix_scores_verdict")
        batch.drop_column("details")
        batch.drop_column("verdict")
    with op.batch_alter_table("profiles") as batch:
        batch.drop_column("sources")
    with op.batch_alter_table("tenders") as batch:
        batch.drop_index("ix_tenders_platform")
        batch.alter_column("deadline_at", existing_type=sa.DateTime(timezone=True), nullable=False)
        batch.drop_column("extra")
        batch.drop_column("remote")
        batch.drop_column("category")
        batch.drop_column("platform")
