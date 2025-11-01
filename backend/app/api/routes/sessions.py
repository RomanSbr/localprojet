from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from app.models.schemas import SessionCreateRequest, SessionRead, SessionUpdateRequest
from app.services.workspace import WorkspaceService, get_workspace_service

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=list[SessionRead], summary="List all active sessions")
async def list_sessions(
    service: WorkspaceService = Depends(get_workspace_service),
) -> list[SessionRead]:
    return await service.list_sessions()


@router.post("", response_model=SessionRead, summary="Create a new workspace session")
async def create_session(
    payload: SessionCreateRequest,
    service: WorkspaceService = Depends(get_workspace_service),
) -> SessionRead:
    return await service.create_session(payload)


@router.get("/{session_id}", response_model=SessionRead, summary="Get session details")
async def read_session(
    session_id: UUID,
    service: WorkspaceService = Depends(get_workspace_service),
) -> SessionRead:
    session = await service.get_session(session_id)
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


@router.patch("/{session_id}", response_model=SessionRead, summary="Update session metadata")
async def update_session(
    session_id: UUID,
    payload: SessionUpdateRequest,
    service: WorkspaceService = Depends(get_workspace_service),
) -> SessionRead:
    return await service.update_session(session_id, payload)
