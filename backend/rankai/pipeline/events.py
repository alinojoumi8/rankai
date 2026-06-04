import asyncio
from collections import deque
from datetime import datetime
from typing import Any

from rankai.schemas.events import SSEEvent, SSEEventType

# Per-job event queues — process-level singleton
_job_queues: dict[str, asyncio.Queue] = {}
# Ring buffer of last 100 events per job (for reconnect replay)
_job_history: dict[str, deque] = {}
_MAX_HISTORY = 100


def get_queue(job_id: str) -> asyncio.Queue:
    if job_id not in _job_queues:
        _job_queues[job_id] = asyncio.Queue(maxsize=500)
        _job_history[job_id] = deque(maxlen=_MAX_HISTORY)
    return _job_queues[job_id]


def cleanup_job(job_id: str) -> None:
    _job_queues.pop(job_id, None)
    _job_history.pop(job_id, None)


def get_history(job_id: str) -> list[SSEEvent]:
    return list(_job_history.get(job_id, []))


async def emit(job_id: str, event_type: SSEEventType, data: dict[str, Any]) -> None:
    event = SSEEvent(
        event=event_type,
        job_id=job_id,
        timestamp=datetime.utcnow(),
        data=data,
    )
    q = get_queue(job_id)
    _job_history[job_id].append(event)
    try:
        q.put_nowait(event)
    except asyncio.QueueFull:
        pass  # drop event if queue full (shouldn't happen in normal use)


async def emit_done(job_id: str) -> None:
    q = get_queue(job_id)
    try:
        q.put_nowait(None)  # sentinel
    except asyncio.QueueFull:
        pass
