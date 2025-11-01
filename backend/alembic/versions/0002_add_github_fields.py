"""add github credentials columns

Revision ID: 0002
Revises: 0001
Create Date: 2025-10-31
"""

from alembic import op
import sqlalchemy as sa


revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("chat_sessions", sa.Column("github_access_token", sa.Text(), nullable=True))
    op.add_column("chat_sessions", sa.Column("github_username", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("chat_sessions", "github_username")
    op.drop_column("chat_sessions", "github_access_token")
