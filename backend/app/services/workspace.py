from __future__ import annotations

import datetime
import structlog
from typing import Sequence
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, status
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.db.session import get_session
from app.models.db import ChatMessage as ChatMessageDB
from app.models.db import ChatSession as ChatSessionDB
from app.models.db import Job as JobDB
from app.models.db import JobStatus, MessageRole
from app.models.schemas import (
    ChatMessage,
    MessageContent,
    Role,
    SessionCreateRequest,
    SessionRead,
    SessionUpdateRequest,
)


class WorkspaceService:
    def __init__(self, session: AsyncSession):
        self._session = session
        self._logger = structlog.get_logger(__name__)

    async def list_sessions(self) -> list[SessionRead]:
        result = await self._session.execute(
            select(ChatSessionDB).order_by(ChatSessionDB.created_at.desc())
        )
        sessions = result.scalars().all()
        return [self._to_read_model(item) for item in sessions]

    async def create_session(self, payload: SessionCreateRequest) -> SessionRead:
        session_id = uuid4()
        name = payload.name or f"workspace-{str(session_id)[:8]}"
        db_obj = ChatSessionDB(
            id=session_id,
            name=name,
            repository_url=payload.repository_url,
            default_branch=payload.default_branch,
        )
        self._session.add(db_obj)
        try:
            await self._session.commit()
            await self._session.refresh(db_obj)
        except Exception:
            await self._session.rollback()
            self._logger.exception("Failed to create session", session_id=session_id, payload=payload.model_dump())
            raise
        return self._to_read_model(db_obj)

    async def get_session(self, session_id: UUID) -> ChatSessionDB:
        result = await self._session.execute(
            select(ChatSessionDB).where(ChatSessionDB.id == session_id)
        )
        try:
            return result.scalar_one()
        except NoResultFound as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.") from exc

    async def append_message(
        self,
        session_id: UUID,
        role: Role,
        content: str,
        meta: dict | None = None,
    ) -> ChatMessage:
        await self._ensure_session_exists(session_id)
        db_message = ChatMessageDB(
            session_id=session_id,
            role=MessageRole(role.value),
            content=content,
            meta=meta or {},
        )
        self._session.add(db_message)
        await self._session.commit()
        await self._session.refresh(db_message)
        await self._touch_session(session_id)
        return self._to_message_model(db_message)

    async def get_messages(self, session_id: UUID) -> list[ChatMessage]:
        await self._ensure_session_exists(session_id)
        result = await self._session.execute(
            select(ChatMessageDB).where(ChatMessageDB.session_id == session_id).order_by(ChatMessageDB.created_at)
        )
        return [self._to_message_model(item) for item in result.scalars().all()]

    async def update_session(self, session_id: UUID, payload: SessionUpdateRequest) -> SessionRead:
        session = await self.get_session(session_id)
        changed = False
        if payload.repository_url is not None and payload.repository_url != session.repository_url:
            session.repository_url = payload.repository_url
            changed = True
        if payload.default_branch is not None and payload.default_branch != session.default_branch:
            session.default_branch = payload.default_branch
            changed = True

        if changed:
            session.updated_at = datetime.datetime.now(datetime.timezone.utc)
            self._session.add(session)
            await self._session.commit()
            await self._session.refresh(session)

        return self._to_read_model(session)

    async def set_github_credentials(
        self,
        session_id: UUID,
        *,
        access_token: str,
        username: str | None = None,
    ) -> SessionRead:
        session = await self.get_session(session_id)
        session.github_access_token = access_token
        session.github_username = username
        session.updated_at = datetime.datetime.now(datetime.timezone.utc)
        self._session.add(session)
        await self._session.commit()
        await self._session.refresh(session)
        return self._to_read_model(session)

    async def clear_github_credentials(self, session_id: UUID) -> SessionRead:
        session = await self.get_session(session_id)
        session.github_access_token = None
        session.github_username = None
        session.updated_at = datetime.datetime.now(datetime.timezone.utc)
        self._session.add(session)
        await self._session.commit()
        await self._session.refresh(session)
        return self._to_read_model(session)

    async def record_job(
        self,
        session_id: UUID,
        command: str,
        *,
        cwd: str | None = None,
        tool_call_id: UUID | None = None,
    ) -> JobDB:
        await self._ensure_session_exists(session_id)
        db_job = JobDB(
            session_id=session_id,
            command=command,
            cwd=cwd,
            tool_call_id=tool_call_id,
            status=JobStatus.QUEUED,
        )
        self._session.add(db_job)
        await self._session.commit()
        await self._session.refresh(db_job)
        return db_job

    async def update_job_status(
        self,
        job_id: UUID,
        status: JobStatus,
        *,
        exit_code: int | None = None,
        stdout: str | None = None,
        stderr: str | None = None,
    ) -> JobDB:
        result = await self._session.execute(select(JobDB).where(JobDB.id == job_id))
        try:
            job = result.scalar_one()
        except NoResultFound as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.") from exc

        now = datetime.datetime.now(datetime.timezone.utc)
        if status == JobStatus.RUNNING:
            job.started_at = now
        if status in (JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELLED):
            job.finished_at = now
            job.exit_code = exit_code

        job.status = status
        if stdout is not None:
            job.stdout = stdout
        if stderr is not None:
            job.stderr = stderr

        await self._session.commit()
        await self._session.refresh(job)
        return job

    async def list_jobs(self, session_id: UUID) -> list[JobDB]:
        await self._ensure_session_exists(session_id)
        result = await self._session.execute(
            select(JobDB).where(JobDB.session_id == session_id).order_by(JobDB.created_at.desc())
        )
        return result.scalars().all()

    async def _ensure_session_exists(self, session_id: UUID) -> None:
        await self.get_session(session_id)

    async def _touch_session(self, session_id: UUID) -> None:
        session = await self.get_session(session_id)
        session.updated_at = datetime.datetime.now(datetime.timezone.utc)
        self._session.add(session)
        await self._session.commit()

    def _to_read_model(self, session: ChatSessionDB) -> SessionRead:
        return SessionRead(
            id=session.id,
            name=session.name,
            repository_url=session.repository_url,
            default_branch=session.default_branch,
            github_connected=bool(session.github_access_token),
            github_username=session.github_username,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    def _to_message_model(self, message: ChatMessageDB) -> ChatMessage:
        stored_role = message.role.value if isinstance(message.role, MessageRole) else message.role
        return ChatMessage(
            id=message.id,
            role=Role(stored_role),
            content=[MessageContent(text=message.content)],
            created_at=message.created_at,
            meta=message.meta or {},
        )


async def get_workspace_service(session: AsyncSession = Depends(get_session)) -> WorkspaceService:
    return WorkspaceService(session)
