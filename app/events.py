"""A tiny real-time event bus over WebSockets.

Every connected client receives every event (video_ingested,
transcript_ready, insights_ready, ...) as JSON. This is the "real-time
WebSocket event bus" piece of KairoX: it lets a dashboard update live as
background ingestion/transcription/analysis work completes, instead of
polling.
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import WebSocket


class EventBus:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def broadcast(self, event_type: str, payload: dict[str, Any]) -> None:
        message = json.dumps({"event": event_type, "data": payload})
        dead: list[WebSocket] = []
        async with self._lock:
            connections = list(self._connections)
        for connection in connections:
            try:
                await connection.send_text(message)
            except Exception:
                dead.append(connection)
        if dead:
            async with self._lock:
                for connection in dead:
                    self._connections.discard(connection)

    @property
    def connection_count(self) -> int:
        return len(self._connections)


event_bus = EventBus()
