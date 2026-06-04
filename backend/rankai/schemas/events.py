from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel


class SSEEventType(str, Enum):
    PROGRESS = "progress"
    STAGE_START = "stage_start"
    STAGE_END = "stage_end"
    PAGE_CRAWLED = "page_crawled"
    ISSUE_FOUND = "issue_found"
    SCORE_READY = "score_ready"
    AI_CHUNK = "ai_chunk"
    COMPLETE = "complete"
    ERROR = "error"


class SSEEvent(BaseModel):
    event: SSEEventType
    job_id: str
    timestamp: datetime
    data: dict[str, Any]
