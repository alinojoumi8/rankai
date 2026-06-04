import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, HttpUrl

from rankai.services.crawler import crawl
from rankai.services.backlinks import analyze_backlinks
from rankai.utils.rate_limiter import InMemoryRateLimiter
from rankai.config import get_settings

settings = get_settings()
router = APIRouter(tags=["backlinks"])

_rate_limiter = InMemoryRateLimiter(
    max_requests=20,
    window_seconds=3600,
)


class BacklinksRequest(BaseModel):
    url: HttpUrl
    max_pages: int = Field(default=10, ge=1, le=30)


def _get_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/backlinks/analyze")
async def analyze_backlinks_endpoint(req: BacklinksRequest, request: Request):
    ip = _get_ip(request)
    if not await _rate_limiter.is_allowed(ip):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Maximum 20 backlink analyses per hour.",
        )

    url = str(req.url)

    try:
        crawl_result = await crawl(url, max_pages=req.max_pages, depth=2)
        result = await analyze_backlinks(crawl_result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Backlink analysis failed: {exc}") from exc

    return {
        "job_id": str(uuid.uuid4()),
        "url": url,
        **result,
        "analyzed_at": datetime.utcnow().isoformat(),
    }
