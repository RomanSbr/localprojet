from __future__ import annotations

from typing import Any, AsyncIterator

import httpx
import json
from fastapi import Depends
from tenacity import AsyncRetrying, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import Settings, get_settings


class AgentTransportError(RuntimeError):
    """Raised when the agent returns an unexpected response."""


class AgentClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._base_url = self._resolve_base_url(settings)
        self._headers = {}
        token_value = None
        if settings.timeweb_agent_token is not None:
            token_value = settings.timeweb_agent_token.get_secret_value().strip()
        if token_value:
            self._headers["Authorization"] = f"Bearer {token_value}"

    async def chat_completion(self, messages: list[dict[str, Any]], stream: bool = False) -> dict[str, Any]:
        if stream:
            raise AgentTransportError("Use stream_chat_completion for streaming responses.")
        payload = {"messages": messages, "stream": False}
        return await self._post("/chat/completions", json=payload)

    async def stream_chat_completion(
        self, messages: list[dict[str, Any]]
    ) -> AsyncIterator[dict[str, Any]]:
        payload = {"messages": messages, "stream": True}
        async for event in self._post_stream("/chat/completions", json=payload):
            yield event

    async def list_models(self) -> dict[str, Any]:
        return await self._get("/models")

    async def _post(
        self,
        path: str,
        *,
        json: dict[str, Any],
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as client:
            async for attempt in AsyncRetrying(
                stop=stop_after_attempt(3),
                wait=wait_exponential(multiplier=1, min=1, max=10),
                retry=retry_if_exception_type(httpx.RequestError),
            ):
                with attempt:
                    response = await client.post(url, json=json, headers=self._headers)
                    response.raise_for_status()
                    data = response.json()
                    if not isinstance(data, dict):
                        raise AgentTransportError("Agent returned non-JSON response")
                    return data

    async def _post_stream(
        self,
        path: str,
        *,
        json: dict[str, Any],
    ) -> AsyncIterator[dict[str, Any]]:
        url = f"{self._base_url}{path}"
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0)) as client:
            async with client.stream("POST", url, json=json, headers=self._headers) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    yield json.loads(line)

    async def _get(self, path: str) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
            response = await client.get(url, headers=self._headers)
            response.raise_for_status()
            return response.json()

    def _resolve_base_url(self, settings: Settings) -> str:
        template = str(settings.timeweb_agent_base_url).rstrip("/")
        access_id = settings.timeweb_agent_access_id.strip()

        if "{agent_access_id}" in template:
            return template.format(agent_access_id=access_id)

        if access_id and access_id not in template:
            return f"https://agent.timeweb.cloud/api/v1/cloud-ai/agents/{access_id}/v1"

        return template


def get_agent_client(settings: Settings = Depends(get_settings)) -> AgentClient:
    return AgentClient(settings)
