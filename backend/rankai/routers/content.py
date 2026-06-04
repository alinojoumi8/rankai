import asyncio
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy.ext.asyncio import AsyncSession

from rankai.database import get_db
from rankai.services import crawler as crawler_svc
from rankai.services.content_quality import analyze_content_quality
from rankai.services.eeat import analyze_eeat
from rankai.services.content_engine import analyze_content_engine
from rankai.utils.rate_limiter import InMemoryRateLimiter

router = APIRouter(tags=["content"])

_rate_limiter = InMemoryRateLimiter(max_requests=20, window_seconds=3600)
_executor = ThreadPoolExecutor(max_workers=2)


class ContentAnalysisRequest(BaseModel):
    url: HttpUrl
    max_pages: int = Field(default=5, ge=1, le=20)
    include_ai_rewrites: bool = True


def _get_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/content/analyze")
async def analyze_content(
    req: ContentAnalysisRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    ip = _get_ip(request)
    if not await _rate_limiter.is_allowed(ip):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Maximum 20 content analyses per hour.",
        )

    url = str(req.url)

    try:
        crawl_result = await crawler_svc.crawl(url, max_pages=req.max_pages, depth=1)

        loop = asyncio.get_event_loop()

        content_quality_future = loop.run_in_executor(
            _executor, analyze_content_quality, crawl_result
        )
        eeat_future = loop.run_in_executor(
            _executor, analyze_eeat, crawl_result
        )

        content_quality_result, eeat_result, content_engine_result = await asyncio.gather(
            content_quality_future,
            eeat_future,
            analyze_content_engine(crawl_result),
        )

        content_score: int = content_quality_result.get("score", 0)
        eeat_score: int = eeat_result.get("score", 0)

        return {
            "job_id": str(uuid.uuid4()),
            "url": url,
            "pages_analyzed": len(crawl_result.pages),
            "content_engine": content_engine_result,
            "content_quality": content_quality_result,
            "eeat": eeat_result,
            "content_score": content_score,
            "eeat_score": eeat_score,
            "analyzed_at": datetime.now(timezone.utc).isoformat(),
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Content analysis failed: {str(exc)[:200]}",
        ) from exc
