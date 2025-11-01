from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.models.schemas import (
    FileReadResponse,
    FileUpdateRequest,
    FileUpdateResponse,
    GitDiffResponse,
    GitRepoInfo,
    RepoTreeNode,
)
from app.services.github import GitHubWorkspaceService, get_github_service
from app.services.workspace import WorkspaceService, get_workspace_service

router = APIRouter(prefix="/github", tags=["github"])


@router.get("/repos", response_model=list[GitRepoInfo], summary="List GitHub repositories")
async def list_repos(
    owner: str | None = Query(default=None, description="Owner or org to list repos for"),
    session_id: UUID | None = None,
    service: GitHubWorkspaceService = Depends(get_github_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> list[GitRepoInfo]:
    token = await _get_session_token(session_id, workspace)
    return service.list_repositories(owner=owner, token=token)


@router.get(
    "/file",
    response_model=FileReadResponse,
    summary="Read file from repository workspace",
)
async def read_file(
    repo_url: str,
    path: str,
    branch: str | None = None,
    session_id: UUID | None = None,
    service: GitHubWorkspaceService = Depends(get_github_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> FileReadResponse:
    token = await _get_session_token(session_id, workspace, optional=True)
    return service.read_file(repo_url=repo_url, path=path, branch=branch, token=token)


@router.put(
    "/file",
    response_model=FileUpdateResponse,
    summary="Update file within workspace and commit changes",
)
async def update_file(
    repo_url: str,
    payload: FileUpdateRequest,
    session_id: UUID | None = None,
    service: GitHubWorkspaceService = Depends(get_github_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> FileUpdateResponse:
    token = await _get_session_token(session_id, workspace)
    return service.update_file(repo_url=repo_url, request=payload, token=token)


@router.post(
    "/push",
    summary="Push current branch to remote origin",
)
async def push_branch(
    repo_url: str,
    branch: str | None = None,
    upstream: str | None = None,
    session_id: UUID | None = None,
    service: GitHubWorkspaceService = Depends(get_github_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> dict[str, str]:
    token = await _get_session_token(session_id, workspace)
    commit_hash = service.push_branch(repo_url=repo_url, branch=branch, upstream=upstream, token=token)
    return {"commit_hash": commit_hash}


@router.delete(
    "/workspace",
    summary="Delete local workspace copy",
)
async def drop_workspace(
    repo_url: str,
    session_id: UUID | None = None,
    service: GitHubWorkspaceService = Depends(get_github_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> dict[str, str]:
    token = await _get_session_token(session_id, workspace, optional=True)
    service.drop_workspace(repo_url=repo_url)
    return {"status": "deleted"}


@router.get(
    "/tree",
    response_model=list[RepoTreeNode],
    summary="Получить дерево файлов",
)
async def list_tree(
    repo_url: str,
    branch: str | None = None,
    path: str = ".",
    depth: int = Query(default=2, ge=1, le=5),
    session_id: UUID | None = None,
    service: GitHubWorkspaceService = Depends(get_github_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> list[RepoTreeNode]:
    token = await _get_session_token(session_id, workspace, optional=True)
    return service.list_tree(repo_url=repo_url, branch=branch, path=path, depth=depth, token=token)


@router.get(
    "/diff",
    response_model=GitDiffResponse,
    summary="Получить git diff",
)
async def get_diff(
    repo_url: str,
    branch: str | None = None,
    path: str | None = None,
    staged: bool = False,
    session_id: UUID | None = None,
    service: GitHubWorkspaceService = Depends(get_github_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> GitDiffResponse:
    token = await _get_session_token(session_id, workspace, optional=True)
    diff = service.diff(repo_url=repo_url, branch=branch, path=path, staged=staged, token=token)
    return GitDiffResponse(diff=diff)


@router.get(
    "/branches",
    response_model=list[str],
    summary="Получить ветки репозитория",
)
async def list_branches(
    repo_full_name: str,
    session_id: UUID,
    service: GitHubWorkspaceService = Depends(get_github_service),
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> list[str]:
    token = await _get_session_token(session_id, workspace)
    return service.list_branches(repo_full_name, token)


async def _get_session_token(
    session_id: UUID | None,
    workspace: WorkspaceService,
    optional: bool = False,
) -> str | None:
    if session_id is None:
        if optional:
            return None
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="session_id is required")

    session = await workspace.get_session(session_id)
    if not session.github_access_token:
        if optional:
            return None
        raise HTTPException(
            status_code=status.HTTP_412_PRECONDITION_FAILED,
            detail="GitHub авторизация не выполнена для этой сессии",
        )
    return session.github_access_token
