from __future__ import annotations

from uuid import UUID

import json

import structlog

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.services.events import event_bus
from app.services.workspace import WorkspaceService, get_workspace_service

router = APIRouter()
logger = structlog.get_logger(__name__)


@router.websocket("/ws/sessions/{session_id}")
async def session_websocket(
    websocket: WebSocket,
    session_id: UUID,
    workspace: WorkspaceService = Depends(get_workspace_service),
) -> None:
    logger.info("ws_connection_attempt", session_id=str(session_id))
    await event_bus.connect(session_id, websocket)
    try:
        messages = await workspace.get_messages(session_id)
        for message in messages:
            await websocket.send_json(
                {
                    "type": "history",
                    "payload": {
                        "id": str(message.id),
                        "role": message.role.value,
                        "content": message.content[0].text,
                        "created_at": message.created_at.isoformat(),
                    },
                }
            )

        for job in await workspace.list_jobs(session_id):
            try:
                command = json.loads(job.command) if job.command else []
            except json.JSONDecodeError:
                command = job.command
            await websocket.send_json(
                {
                    "type": "job",
                    "payload": {
                        "id": str(job.id),
                        "status": job.status.value,
                        "command": command,
                        "stdout": job.stdout,
                        "stderr": job.stderr,
                        "created_at": job.created_at.isoformat(),
                        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
                    },
                }
            )

        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await event_bus.disconnect(session_id, websocket)
