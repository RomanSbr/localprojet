from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

import structlog
import httpx

from app.models.schemas import ChatRequest, ChatResponse, Role
from app.services.agent import AgentClient, get_agent_client
from app.services.events import event_bus
from app.services.github import GitHubWorkspaceService, get_github_service
from app.services.job_runner import job_runner
from app.services.workspace import WorkspaceService, get_workspace_service

router = APIRouter(prefix="/sessions/{session_id}/chat", tags=["chat"])
logger = structlog.get_logger(__name__)


@router.post("/messages", response_model=ChatResponse, summary="Send chat message to AI agent")
async def send_message(
    session_id: UUID,
    payload: ChatRequest,
    agent: AgentClient = Depends(get_agent_client),
    workspace: WorkspaceService = Depends(get_workspace_service),
    github: GitHubWorkspaceService = Depends(get_github_service),
) -> ChatResponse:
    if payload.stream:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Streaming responses are not yet supported. Use websockets.",
        )

    user_message = await workspace.append_message(session_id, Role.USER, payload.message)
    await event_bus.broadcast(
        session_id,
        {
            "type": "message",
            "payload": {
                "id": str(user_message.id),
                "role": user_message.role.value,
                "content": payload.message,
                "created_at": user_message.created_at.isoformat(),
            },
        },
    )

    def build_message_payload(message) -> dict:
        content_items = []
        for item in message.content:
            content_items.append({"type": "text", "text": item.text})
        return {"role": message.role.value, "content": content_items}

    messages_payload = [build_message_payload(message) for message in await workspace.get_messages(session_id)]

    try:
        agent_response = await agent.chat_completion(messages_payload, stream=False)
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        logger.warning(
            "Agent request failed",
            session_id=session_id,
            status=exc.response.status_code,
            response_text=exc.response.text,
        )
        message_text = (
            "Не удалось получить ответ от агента (код {status}). Проверьте токен и права доступа."
        ).format(status=exc.response.status_code)
        saved_message = await workspace.append_message(
            session_id,
            Role.ASSISTANT,
            message_text,
            meta={"error": exc.response.text},
        )
        await event_bus.broadcast(
            session_id,
            {
                "type": "message",
                "payload": {
                    "id": str(saved_message.id),
                    "role": saved_message.role.value,
                    "content": message_text,
                    "created_at": saved_message.created_at.isoformat(),
                    "finish_reason": "error",
                },
            },
        )
        return ChatResponse(message_id=saved_message.id, content=message_text, finish_reason="error")
    except Exception as exc:
        logger.warning("Agent request failed", session_id=session_id, error=str(exc))
        fallback_message = "Не удалось получить ответ от агента. Попробуйте позже."
        saved_message = await workspace.append_message(
            session_id,
            Role.ASSISTANT,
            fallback_message,
            meta={"error": str(exc)},
        )
        await event_bus.broadcast(
            session_id,
            {
                "type": "message",
                "payload": {
                    "id": str(saved_message.id),
                    "role": saved_message.role.value,
                    "content": fallback_message,
                    "created_at": saved_message.created_at.isoformat(),
                    "finish_reason": "error",
                },
            },
        )
        return ChatResponse(message_id=saved_message.id, content=fallback_message, finish_reason="error")
    try:
        choice = agent_response["choices"][0]
        assistant_content = choice["message"]["content"]
        if isinstance(assistant_content, list):
            assistant_message = "".join(
                part.get("text", "") for part in assistant_content if part.get("type") == "text"
            )
        else:
            assistant_message = assistant_content
        finish_reason = choice.get("finish_reason")
    except (KeyError, IndexError) as exc:
        logger.exception("Invalid agent response structure", session_id=session_id)
        error_message = "Агент вернул неожиданный ответ. Попробуйте позже."
        saved_message = await workspace.append_message(
            session_id,
            Role.ASSISTANT,
            error_message,
            meta={"error": "invalid_agent_response"},
        )
        await event_bus.broadcast(
            session_id,
            {
                "type": "message",
                "payload": {
                    "id": str(saved_message.id),
                    "role": saved_message.role.value,
                    "content": error_message,
                    "created_at": saved_message.created_at.isoformat(),
                    "finish_reason": "error",
                },
            },
        )
        return ChatResponse(message_id=saved_message.id, content=error_message, finish_reason="error")

    tool_calls = choice.get("message", {}).get("tool_calls") or []
    saved_message = await workspace.append_message(
        session_id,
        Role.ASSISTANT,
        assistant_message,
        meta={"tool_calls": tool_calls} if tool_calls else None,
    )
    await event_bus.broadcast(
        session_id,
        {
            "type": "message",
            "payload": {
                "id": str(saved_message.id),
                "role": saved_message.role.value,
                "content": assistant_message,
                "created_at": saved_message.created_at.isoformat(),
                "finish_reason": finish_reason,
            },
        },
    )

    if tool_calls:
        session = await workspace.get_session(session_id)
        if not session.repository_url:
            raise HTTPException(
                status_code=status.HTTP_412_PRECONDITION_FAILED,
                detail="Session does not have an attached repository for tool execution.",
            )

        ctx = github.ensure_workspace(session.repository_url, session.default_branch, session.github_access_token)
        for call in tool_calls:
            function = call.get("function", {})
            name = function.get("name")
            arguments_raw = function.get("arguments") or "{}"
            try:
                arguments = json.loads(arguments_raw)
            except json.JSONDecodeError:
                arguments = {}

            command = _resolve_tool_command(name, arguments)
            if not command:
                continue

            tool_call_id = call.get("id")
            await job_runner.dispatch_job(
                session_id=session.id,
                command=command,
                cwd=str(ctx.path),
                tool_call_id=UUID(tool_call_id) if tool_call_id else None,
                workspace=workspace,
            )

    return ChatResponse(message_id=saved_message.id, content=assistant_message, finish_reason=finish_reason)


def _resolve_tool_command(name: str | None, arguments: dict) -> list[str] | None:
    if not name:
        return None

    if name == "run_tests":
        cmd = arguments.get("command") or "pytest"
    elif name == "run_build":
        cmd = arguments.get("command") or "npm run build"
    else:
        return None

    if isinstance(cmd, str):
        return ["bash", "-lc", cmd]
    if isinstance(cmd, list):
        return [str(part) for part in cmd]
    return None
