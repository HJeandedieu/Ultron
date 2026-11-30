import asyncio
import json
import secrets
from contextlib import suppress
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

import config
from events import broadcaster, make_event


router = APIRouter()

ALLOWED_ORIGINS = {
    "http://localhost:5175",
    "http://127.0.0.1:5175",
    "https://tauri.localhost",
    "http://tauri.localhost",
}


async def send_events(websocket: WebSocket, queue: asyncio.Queue) -> None:
    loop = asyncio.get_running_loop()
    next_heartbeat = loop.time() + 30

    while True:
        remaining = max(0, next_heartbeat - loop.time())

        try:
            message = await asyncio.wait_for(
                queue.get(),
                timeout=remaining,
            )
        except asyncio.TimeoutError:
            message = make_event(
                "HEARTBEAT",
                {
                    "server_time": (
                        datetime.now(timezone.utc)
                        .isoformat(timespec="seconds")
                        .replace("+00:00", "Z")
                    )
                },
            )
            next_heartbeat = loop.time() + 30

        if message is None:
            await websocket.close(
                code=1013,
                reason="Event queue full. Reconnect and refresh state.",
            )
            return

        await asyncio.wait_for(
            websocket.send_json(message),
            timeout=10,
        )


async def watch_disconnect(websocket: WebSocket) -> None:
    while True:
        message = await websocket.receive()

        if message["type"] == "websocket.disconnect":
            return

        text = message.get("text")
        binary = message.get("bytes")

        size = (
            len(text.encode("utf-8"))
            if text is not None
            else len(binary or b"")
        )

        if size > 65536:
            await websocket.close(code=1009, reason="Message too large")
            return

        # This endpoint accepts no commands after authentication.
        await websocket.close(code=1008, reason="Unexpected client message")
        return


@router.websocket("/ws")
async def event_socket(websocket: WebSocket) -> None:
    await websocket.accept()

    if websocket.headers.get("origin") not in ALLOWED_ORIGINS:
        await websocket.close(code=4403, reason="Origin not allowed")
        return

    try:
        raw = await asyncio.wait_for(
            websocket.receive_text(),
            timeout=5,
        )

        if len(raw.encode("utf-8")) > 4096:
            await websocket.close(code=4401, reason="Invalid authentication")
            return

        authentication = json.loads(raw)

        valid = (
            isinstance(authentication, dict)
            and authentication.get("type") == "authenticate"
            and isinstance(authentication.get("token"), str)
            and secrets.compare_digest(
                authentication["token"].encode("utf-8"),
                config.SESSION_TOKEN.encode("utf-8"),
            )
        )

        if not valid:
            await websocket.close(code=4401, reason="Invalid authentication")
            return

    except (asyncio.TimeoutError, ValueError, KeyError):
        await websocket.close(code=4401, reason="Invalid authentication")
        return
    except WebSocketDisconnect:
        return

    queue = broadcaster.subscribe()
    tasks = []

    try:
        await asyncio.wait_for(
            websocket.send_json(
                make_event("SESSION_READY", {"api_version": "v1"})
            ),
            timeout=10,
        )

        tasks = [
            asyncio.create_task(send_events(websocket, queue)),
            asyncio.create_task(watch_disconnect(websocket)),
        ]

        done, _ = await asyncio.wait(
            tasks,
            return_when=asyncio.FIRST_COMPLETED,
        )

        for task in done:
            task.result()

    except (WebSocketDisconnect, OSError, asyncio.TimeoutError):
        pass
    finally:
        broadcaster.unsubscribe(queue)

        for task in tasks:
            task.cancel()

        for task in tasks:
            with suppress(asyncio.CancelledError):
                await task