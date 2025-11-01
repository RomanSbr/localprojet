from __future__ import annotations

import secrets
from typing import Any
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException, status
from itsdangerous import BadSignature, URLSafeSerializer

from app.core.config import Settings, get_settings

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"


class GitHubOAuthService:
    def __init__(self, settings: Settings) -> None:
        if not settings.github_client_id or not settings.github_client_secret or not settings.github_oauth_callback_url:
            raise RuntimeError("GitHub OAuth is not fully configured")
        self._settings = settings
        self._serializer = URLSafeSerializer(
            secret_key=settings.github_state_secret.get_secret_value(),
            salt="github-oauth-state",
        )

    def build_authorize_url(self, session_id: UUID) -> str:
        state_payload = {
            "session_id": str(session_id),
            "nonce": secrets.token_hex(8),
        }
        state = self._serializer.dumps(state_payload)
        params = {
            "client_id": self._settings.github_client_id,
            "redirect_uri": str(self._settings.github_oauth_callback_url),
            "scope": "repo",
            "state": state,
        }
        query = httpx.QueryParams(params).render()
        return f"{GITHUB_AUTHORIZE_URL}?{query}"

    def parse_state(self, state: str) -> dict[str, Any]:
        try:
            payload = self._serializer.loads(state)
        except BadSignature as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OAuth state") from exc
        return payload

    async def exchange_code_for_token(self, code: str) -> dict[str, Any]:
        data = {
            "client_id": self._settings.github_client_id,
            "client_secret": self._settings.github_client_secret.get_secret_value() if self._settings.github_client_secret else None,
            "code": code,
            "redirect_uri": str(self._settings.github_oauth_callback_url),
        }
        async with httpx.AsyncClient(headers={"Accept": "application/json"}, timeout=30.0) as client:
            response = await client.post(GITHUB_TOKEN_URL, data=data)
            response.raise_for_status()
            token_data = response.json()
            if "access_token" not in token_data:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="GitHub OAuth failed")
            return token_data

    async def fetch_user(self, access_token: str) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        }
        async with httpx.AsyncClient(headers=headers, timeout=30.0) as client:
            response = await client.get(GITHUB_USER_URL)
            response.raise_for_status()
            return response.json()


def get_github_oauth_service(settings: Settings = Depends(get_settings)) -> GitHubOAuthService:
    try:
        return GitHubOAuthService(settings)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=str(exc)) from exc
