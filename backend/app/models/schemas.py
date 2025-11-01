from __future__ import annotations

import datetime
from enum import Enum
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class Role(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class MessageContent(BaseModel):
    type: Literal["text"] = "text"
    text: str


class ChatMessage(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    role: Role
    content: list[MessageContent]
    created_at: datetime.datetime = Field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc))
    meta: dict[str, Any] | None = None


class SessionCreateRequest(BaseModel):
    name: str | None = None
    repository_url: str | None = None
    default_branch: str | None = None


class SessionRead(BaseModel):
    id: UUID
    name: str
    repository_url: str | None
    default_branch: str | None
    github_connected: bool
    github_username: str | None = None
    created_at: datetime.datetime
    updated_at: datetime.datetime


class SessionUpdateRequest(BaseModel):
    repository_url: str | None = None
    default_branch: str | None = None


class ChatRequest(BaseModel):
    message: str
    stream: bool = False


class ChatResponse(BaseModel):
    message_id: UUID
    content: str
    finish_reason: str | None = None


class GitRepoInfo(BaseModel):
    name: str
    full_name: str | None = None
    ssh_url: str | None = None
    https_url: str | None = None
    default_branch: str | None = None
    description: str | None = None


class FileReadResponse(BaseModel):
    path: str
    content: str
    encoding: str = "utf-8"
    last_commit: str | None = None


class FileUpdateRequest(BaseModel):
    path: str
    content: str
    commit_message: str | None = None
    branch: str | None = None


class FileUpdateResponse(BaseModel):
    path: str
    branch: str
    commit_hash: str | None = None


class RepoTreeNode(BaseModel):
    type: Literal["file", "directory"]
    name: str
    path: str
    size: int | None = None
    modified_at: float | None = None
    children: list["RepoTreeNode"] | None = None
    has_more: bool | None = None


class GitDiffResponse(BaseModel):
    diff: str
