import datetime
from enum import Enum
from typing import Any, List, Optional
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, JSON, String, Text, text
from sqlmodel import Field, Relationship, SQLModel


def utcnow() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


class ChatSession(SQLModel, table=True):
    __tablename__ = "chat_sessions"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    name: str
    repository_url: Optional[str] = Field(default=None, index=True)
    default_branch: Optional[str] = None
    github_access_token: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    github_username: Optional[str] = Field(default=None, sa_column=Column(Text, nullable=True))
    created_at: datetime.datetime = Field(
        default_factory=utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=text("now()"), nullable=False),
    )
    updated_at: datetime.datetime = Field(
        default_factory=utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=text("now()"), nullable=False),
    )

    messages: List["ChatMessage"] = Relationship(back_populates="session", sa_relationship_kwargs={"lazy": "selectin"})
    jobs: List["Job"] = Relationship(back_populates="session", sa_relationship_kwargs={"lazy": "selectin"})


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ChatMessage(SQLModel, table=True):
    __tablename__ = "chat_messages"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    session_id: UUID = Field(foreign_key="chat_sessions.id", index=True)
    role: MessageRole = Field(sa_column=Column(String, nullable=False))
    content: str
    meta: Optional[dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    created_at: datetime.datetime = Field(
        default_factory=utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=text("now()"), nullable=False),
    )

    session: Optional["ChatSession"] = Relationship(back_populates="messages")


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Job(SQLModel, table=True):
    __tablename__ = "jobs"

    id: UUID = Field(default_factory=uuid4, primary_key=True, index=True)
    session_id: UUID = Field(foreign_key="chat_sessions.id", index=True)
    tool_call_id: Optional[UUID] = Field(default=None, index=True)
    command: str
    cwd: Optional[str] = None
    status: JobStatus = Field(
        default=JobStatus.QUEUED,
        sa_column=Column(String, nullable=False, index=True),
    )
    exit_code: Optional[int] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None
    created_at: datetime.datetime = Field(
        default_factory=utcnow,
        sa_column=Column(DateTime(timezone=True), server_default=text("now()"), nullable=False),
    )
    started_at: Optional[datetime.datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )
    finished_at: Optional[datetime.datetime] = Field(
        default=None,
        sa_column=Column(DateTime(timezone=True), nullable=True),
    )

    session: Optional["ChatSession"] = Relationship(back_populates="jobs")
