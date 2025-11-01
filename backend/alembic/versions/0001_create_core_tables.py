"""create core tables

Revision ID: 0001
Revises: 
Create Date: 2024-07-01
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)

    has_chat_sessions = inspector.has_table("chat_sessions")
    if not has_chat_sessions:
        op.create_table(
            "chat_sessions",
            sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column("repository_url", sa.String(), nullable=True),
            sa.Column("default_branch", sa.String(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )

    has_chat_messages = inspector.has_table("chat_messages")
    if not has_chat_messages:
        op.create_table(
            "chat_messages",
            sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("role", sa.String(), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("meta", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_chat_messages_session_id", "chat_messages", ["session_id"], unique=False)
    else:
        existing_message_indexes = {idx["name"] for idx in inspector.get_indexes("chat_messages")}
        if "ix_chat_messages_session_id" not in existing_message_indexes:
            op.create_index("ix_chat_messages_session_id", "chat_messages", ["session_id"], unique=False)

    has_jobs = inspector.has_table("jobs")
    if not has_jobs:
        op.create_table(
            "jobs",
            sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("tool_call_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("command", sa.Text(), nullable=False),
            sa.Column("cwd", sa.String(), nullable=True),
            sa.Column("status", sa.String(), nullable=False),
            sa.Column("exit_code", sa.Integer(), nullable=True),
            sa.Column("stdout", sa.Text(), nullable=True),
            sa.Column("stderr", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_jobs_session_id", "jobs", ["session_id"], unique=False)
        op.create_index("ix_jobs_status", "jobs", ["status"], unique=False)
    else:
        existing_job_indexes = {idx["name"] for idx in inspector.get_indexes("jobs")}
        if "ix_jobs_session_id" not in existing_job_indexes:
            op.create_index("ix_jobs_session_id", "jobs", ["session_id"], unique=False)
        if "ix_jobs_status" not in existing_job_indexes:
            op.create_index("ix_jobs_status", "jobs", ["status"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_jobs_status", table_name="jobs")
    op.drop_index("ix_jobs_session_id", table_name="jobs")
    op.drop_table("jobs")
    op.drop_index("ix_chat_messages_session_id", table_name="chat_messages")
    op.drop_table("chat_messages")
    op.drop_table("chat_sessions")
