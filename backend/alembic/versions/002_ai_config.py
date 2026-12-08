"""Persist encrypted AI configuration per account."""

import sqlalchemy as sa
from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.create_table(
        "ai_configs",
        sa.Column(
            "user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("model", sa.String(160), nullable=False),
        sa.Column("encrypted_key", sa.Text(), nullable=False),
    )


def downgrade():
    op.drop_table("ai_configs")
