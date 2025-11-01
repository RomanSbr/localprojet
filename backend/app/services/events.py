from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Dict, Set
from uuid import UUID

from fastapi import WebSocket


class SessionEventBus:
    def __init__(self) -> None:
        self._connections: Dict[UUID, Set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, session_id: UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[session_id].add(websocket)

    async def disconnect(self, session_id: UUID, websocket: WebSocket) -> None:
        async with self._lock:
            connections = self._connections.get(session_id)
            if connections and websocket in connections:
                connections.remove(websocket)
                if not connections:
                    self._connections.pop(session_id, None)

    async def broadcast(self, session_id: UUID, payload: dict) -> None:
        async with self._lock:
            connections = list(self._connections.get(session_id, []))
        for connection in connections:
            await connection.send_json(payload)


event_bus = SessionEventBus()
