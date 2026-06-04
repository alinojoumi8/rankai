import asyncio
import json
import uuid
from datetime import datetime
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from rankai.database import get_db
from rankai.models.analysis import AnalysisJob
from rankai.schemas.analysis import (
    AnalysisRequest, AnalysisJobCreated, JobStatus, JobListResponse, JobSummary, AnalysisResults,
)
from rankai.pipeline.events import get_queue, emit_done, get_history, cleanup_job
from rankai.pipeline.orchestrator import run_pipeline
from rankai.services.cache import get_cached
from rankai.utils.rate_limiter import InMemoryRateLimiter
from rankai.config import get_settings

settings = get_settings()
router = APIRouter(tags=["analysis"])

_rate_limiter = InMemoryRateLimiter(
    max_requests=settings.RATE_LIMIT_ANALYZE_PER_HOUR,
    window_seconds=3600,
)


def _get_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/analyze", response_model=AnalysisJobCreated, status_code=202)
async def submit_analysis(
    req: AnalysisRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    ip = _get_ip(request)
    if not await _rate_limiter.is_allowed(ip):
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Maximum {settings.RATE_LIMIT_ANALYZE_PER_HOUR} analyses per hour.",
        )

    url = str(req.url)

    # Check cache — if hit, create a completed job immediately
    cached = await get_cached(db, url)
    job_id = str(uuid.uuid4())

    job = AnalysisJob(
        id=job_id,
        url=url,
        normalized_url=url.lower().rstrip("/"),
        status="queued",
        progress=0,
        max_pages=req.max_pages,
        depth=req.depth,
        include_performance=req.include_performance,
        include_ai_insights=req.include_ai_insights,
        created_at=datetime.utcnow(),
        ip_address=ip,
    )

    if cached:
        job.status = "complete"
        job.progress = 100
        job.completed_at = datetime.utcnow()
        job.results_json = json.dumps(cached, default=str)
        job.cache_hit = True
        db.add(job)
        await db.commit()

        # Immediately push complete event to SSE queue
        async def emit_cache_hit():
            from rankai.pipeline.events import emit, SSEEventType
            await emit(job_id, SSEEventType.COMPLETE, {
                "job_id": job_id,
                "cached": True,
                "scores": cached.get("scores", {}),
                "progress": 100,
            })
            await emit_done(job_id)
        background_tasks.add_task(emit_cache_hit)
    else:
        db.add(job)
        await db.commit()
        background_tasks.add_task(
            run_pipeline,
            job_id, url, req.max_pages, req.depth,
            req.include_performance, req.include_ai_insights,
        )

    estimated = max(10, req.max_pages * 3 + (30 if req.include_ai_insights else 0))

    return AnalysisJobCreated(
        job_id=job_id,
        status="queued" if not cached else "complete",
        url=url,
        estimated_seconds=estimated,
        stream_url=f"/api/v1/stream/{job_id}",
        created_at=job.created_at,
    )


@router.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    limit: int = 20,
    offset: int = 0,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(AnalysisJob).order_by(AnalysisJob.created_at.desc()).offset(offset).limit(limit)
    if status:
        stmt = stmt.where(AnalysisJob.status == status)
    result = await db.execute(stmt)
    jobs = result.scalars().all()

    count_stmt = select(func.count()).select_from(AnalysisJob)
    if status:
        count_stmt = count_stmt.where(AnalysisJob.status == status)
    total = (await db.execute(count_stmt)).scalar() or 0

    summaries = []
    for job in jobs:
        overall_score = None
        if job.results_json:
            try:
                r = json.loads(job.results_json)
                overall_score = r.get("scores", {}).get("overall", {}).get("score")
            except Exception:
                pass
        summaries.append(JobSummary(
            job_id=job.id,
            url=job.url,
            status=job.status,
            progress=job.progress,
            overall_score=overall_score,
            created_at=job.created_at,
            completed_at=job.completed_at,
            cached=job.cache_hit,
        ))

    return JobListResponse(jobs=summaries, total=total, limit=limit, offset=offset)


@router.get("/jobs/{job_id}", response_model=JobStatus)
async def get_job(job_id: str, db: AsyncSession = Depends(get_db)):
    job = await db.get(AnalysisJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    results = None
    if job.results_json and job.status == "complete":
        try:
            results = AnalysisResults(**json.loads(job.results_json))
        except Exception:
            pass

    # Cache age
    cache_age = None
    if job.cache_hit and job.completed_at:
        diff = datetime.utcnow() - job.completed_at
        cache_age = int(diff.total_seconds() / 60)

    return JobStatus(
        job_id=job.id,
        url=job.url,
        status=job.status,
        progress=job.progress,
        created_at=job.created_at,
        completed_at=job.completed_at,
        error=job.error_message,
        results=results,
        cached=job.cache_hit,
        cache_age_minutes=cache_age,
    )


@router.delete("/jobs/{job_id}", status_code=204)
async def delete_job(job_id: str, db: AsyncSession = Depends(get_db)):
    job = await db.get(AnalysisJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    await db.delete(job)
    await db.commit()
    cleanup_job(job_id)


@router.get("/stream/{job_id}")
async def stream_job(job_id: str, db: AsyncSession = Depends(get_db)):
    # Verify job exists
    job = await db.get(AnalysisJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    async def event_generator() -> AsyncGenerator[str, None]:
        # Replay history for reconnects
        for event in get_history(job_id):
            yield f"event: {event.event.value}\ndata: {event.model_dump_json()}\n\n"

        # If job is already complete (cache hit or already done), don't wait
        if job.status == "complete" and not get_history(job_id):
            from rankai.schemas.events import SSEEventType
            yield f"event: complete\ndata: {json.dumps({'job_id': job_id, 'progress': 100})}\n\n"
            return

        q = get_queue(job_id)
        while True:
            try:
                event = await asyncio.wait_for(q.get(), timeout=30.0)
                if event is None:
                    yield "event: done\ndata: {}\n\n"
                    break
                yield f"event: {event.event.value}\ndata: {event.model_dump_json()}\n\n"
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
