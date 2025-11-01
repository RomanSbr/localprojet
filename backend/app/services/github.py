from __future__ import annotations

import pathlib
import shutil
from contextlib import suppress
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

import httpx
from fastapi import Depends, HTTPException, status
from git import Actor, GitCommandError, Repo

from app.core.config import Settings, get_settings
from app.models.schemas import (
    FileReadResponse,
    FileUpdateRequest,
    FileUpdateResponse,
    GitRepoInfo,
)


class GitHubServiceError(RuntimeError):
    pass


@dataclass
class WorkspaceContext:
    repo_url: str
    path: pathlib.Path
    repo: Repo


class GitHubWorkspaceService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._workspace_root = pathlib.Path(settings.workspace_root)
        self._workspace_root.mkdir(parents=True, exist_ok=True)
        self._pat = settings.github_pat.get_secret_value() if settings.github_pat else None

    def list_repositories(self, owner: str | None = None, token: str | None = None) -> list[GitRepoInfo]:
        auth_token = token or (self._pat if self._pat else None)
        if not auth_token:
            raise HTTPException(
                status_code=status.HTTP_412_PRECONDITION_FAILED,
                detail="GitHub авторизация не выполнена.",
            )

        url = "https://api.github.com/user/repos"
        headers = self._auth_headers(auth_token)
        params = {"per_page": 100, "affiliation": "owner,collaborator,organization_member"}
        if owner:
            url = f"https://api.github.com/users/{owner}/repos"
            params.pop("affiliation", None)

        response = httpx.get(url, headers=headers, params=params, timeout=30.0)
        response.raise_for_status()
        repos = response.json()

        return [
            GitRepoInfo(
                name=repo["name"],
                full_name=repo.get("full_name"),
                https_url=repo.get("clone_url"),
                ssh_url=repo.get("ssh_url"),
                default_branch=repo.get("default_branch"),
                description=repo.get("description"),
            )
            for repo in repos
        ]

    def list_branches(self, repo_full_name: str, token: str) -> list[str]:
        url = f"https://api.github.com/repos/{repo_full_name}/branches"
        headers = self._auth_headers(token)
        response = httpx.get(url, headers=headers, params={"per_page": 100}, timeout=30.0)
        response.raise_for_status()
        data = response.json()
        return [branch["name"] for branch in data]

    def ensure_workspace(self, repo_url: str, branch: str | None = None, token: str | None = None) -> WorkspaceContext:
        repo_path = self._workspace_root / self._workspace_name(repo_url)
        repo_path.mkdir(parents=True, exist_ok=True)

        if not (repo_path / ".git").exists():
            self._clone_repo(repo_url, repo_path, branch, token)

        repo = Repo(str(repo_path))
        repo.git.fetch("--all")
        try:
            if branch:
                repo.git.checkout(branch)
            else:
                repo.git.checkout(repo.active_branch.name)
        except GitCommandError:
            # fallback to default branch
            default_branch = branch or repo.git.symbolic_ref("refs/remotes/origin/HEAD").split("/")[-1]
            repo.git.checkout(default_branch)

        return WorkspaceContext(repo_url=repo_url, path=repo_path, repo=repo)

    def read_file(self, repo_url: str, path: str, branch: str | None = None, token: str | None = None) -> FileReadResponse:
        ctx = self.ensure_workspace(repo_url, branch, token)
        file_path = ctx.path / path
        if not file_path.exists():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
        content = file_path.read_text(encoding="utf-8")
        last_commit = ctx.repo.git.log("-1", "--pretty=format:%H", "--", path)
        return FileReadResponse(path=path, content=content, last_commit=last_commit)

    def update_file(self, repo_url: str, request: FileUpdateRequest, token: str | None = None) -> FileUpdateResponse:
        ctx = self.ensure_workspace(repo_url, request.branch, token)
        file_path = ctx.path / request.path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(request.content, encoding="utf-8")

        repo = ctx.repo
        repo.git.add(request.path)
        commit_message = request.commit_message or f"chore: update {request.path}"
        actor = Actor("AI Assistant", "ai-assistant@example.com")
        repo.index.commit(commit_message, author=actor, committer=actor)
        commit_hash = repo.head.commit.hexsha

        return FileUpdateResponse(path=request.path, branch=repo.active_branch.name, commit_hash=commit_hash)

    def push_branch(self, repo_url: str, branch: str | None = None, upstream: str | None = None, token: str | None = None) -> str:
        ctx = self.ensure_workspace(repo_url, branch, token)
        repo = ctx.repo
        active_branch = repo.active_branch.name
        upstream_branch = upstream or active_branch
        try:
            repo.git.push("origin", f"{active_branch}:{upstream_branch}")
        except GitCommandError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        return repo.head.commit.hexsha

    def reset_workspace(self, repo_url: str, hard: bool = False, token: str | None = None) -> None:
        ctx = self.ensure_workspace(repo_url, branch=None, token=token)
        repo = ctx.repo
        if hard:
            repo.git.reset("--hard")
        repo.git.clean("-fd")

    def drop_workspace(self, repo_url: str) -> None:
        repo_path = self._workspace_root / self._workspace_name(repo_url)
        if repo_path.exists():
            shutil.rmtree(repo_path)

    def list_tree(self, repo_url: str, *, branch: str | None = None, path: str = ".", depth: int = 2, token: str | None = None) -> list[dict[str, Any]]:
        ctx = self.ensure_workspace(repo_url, branch, token)
        root = (ctx.path / path).resolve()
        try:
            root.relative_to(ctx.path)
        except ValueError:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Path escapes repository")
        if not root.exists() or not root.is_dir():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Directory not found.")
        return self._build_tree(ctx.path, root, depth)

    def diff(self, repo_url: str, *, branch: str | None = None, path: str | None = None, staged: bool = False, token: str | None = None) -> str:
        ctx = self.ensure_workspace(repo_url, branch, token)
        args: list[str] = ["git", "diff"]
        if staged:
            args.append("--cached")
        if branch:
            args.append(branch)
        if path:
            args.extend(["--", path])
        return ctx.repo.git.execute(args)

    def _clone_repo(self, repo_url: str, repo_path: pathlib.Path, branch: str | None, token: str | None = None) -> None:
        clone_url = self._inject_token(repo_url, token)
        try:
            Repo.clone_from(clone_url, repo_path, branch=branch)
        except GitCommandError as exc:
            with suppress(Exception):
                shutil.rmtree(repo_path)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    def _inject_token(self, repo_url: str, token: str | None) -> str:
        auth_token = token or self._pat
        if repo_url.startswith("https://") and auth_token:
            return repo_url.replace("https://", f"https://{auth_token}@")
        return repo_url

    def _workspace_name(self, repo_url: str) -> str:
        import hashlib

        sanitized = repo_url.rstrip("/").split("/")[-1].replace(".git", "")
        digest = hashlib.sha1(repo_url.encode("utf-8")).hexdigest()[:8]
        return f"{sanitized}-{digest}"

    def _build_tree(self, root: pathlib.Path, current: pathlib.Path, depth: int) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for entry in sorted(current.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            if entry.name == ".git":
                continue
            rel_path = entry.relative_to(root).as_posix()
            if entry.is_dir():
                has_children = any(child.name != ".git" for child in entry.iterdir())
                children = []
                if depth > 1:
                    children = self._build_tree(root, entry, depth - 1)
                entries.append(
                    {
                        "type": "directory",
                        "name": entry.name,
                        "path": rel_path,
                        "children": children,
                        "has_more": has_children and depth <= 1,
                    }
                )
            else:
                entries.append(
                    {
                        "type": "file",
                        "name": entry.name,
                        "path": rel_path,
                        "size": entry.stat().st_size,
                        "modified_at": entry.stat().st_mtime,
                    }
                )
        return entries

    def _auth_headers(self, token: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        }


def get_github_service(settings: Settings = Depends(get_settings)) -> GitHubWorkspaceService:
    return GitHubWorkspaceService(settings)
