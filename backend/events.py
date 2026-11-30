import asyncio
from datetime import datetime, timezone
from uuid import uuid4


def make_event(event: str, data: dict) -> dict:
    return {
        "event_id": str(uuid4()),
        "event": event,
        "occurred_at": (
            datetime.now(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        ),
        "data": data,
    }


class EventBroadcaster:
    def __init__(self) -> None:
        self._listeners: set[asyncio.Queue] = set()

    def subscribe(self) -> asyncio.Queue:
        queue = asyncio.Queue(maxsize=100)
        self._listeners.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._listeners.discard(queue)

    def publish(self, event: str, data: dict) -> None:
        message = make_event(event, data)

        for queue in tuple(self._listeners):
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                self.unsubscribe(queue)

                while not queue.empty():
                    queue.get_nowait()

                queue.put_nowait(None)


broadcaster = EventBroadcaster()