import asyncio
import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from rankai.models.analysis import AnalysisJob, CrawledPage as DBCrawledPage
from rankai.pipeline.events import emit, emit_done
from rankai.schemas.events import SSEEventType
from rankai.schemas.analysis import AnalysisResults, AIInsights
from rankai.services import (
    crawler as crawler_svc,
    technical_seo,
    ai_readiness,
    content_quality,
    performance as perf_svc,
    eeat,
    scorer,
    claude_ai,
    cache as cache_svc,
)
from rankai.database import AsyncSessionLocal

_executor = ThreadPoolExecutor(max_workers=4)


async def run_pipeline(job_id: str, url: str, max_pages: int, depth: int,
                       include_performance: bool, include_ai_insights: bool) -> None:
    async with AsyncSessionLocal() as db:
        try:
            await _run(db, job_id, url, max_pages, depth, include_performance, include_ai_insights)
        except Exception as exc:
            await _fail(db, job_id, str(exc))
        finally:
            await emit_done(job_id)


async def _run(db: AsyncSession, job_id: str, url: str, max_pages: int, depth: int,
               include_performance: bool, include_ai_insights: bool) -> None:

    # Mark started
    job = await db.get(AnalysisJob, job_id)
    if not job:
        return
    job.status = "crawling"
    job.started_at = datetime.utcnow()
    job.progress = 5
    await db.commit()

    await emit(job_id, SSEEventType.STAGE_START, {
        "stage": "crawling",
        "message": f"Crawling {url}",
        "progress": 5,
    })

    # ── Stage 1: Crawl ──────────────────────────────────────────
    crawled_count = [0]

    async def on_page(page: crawler_svc.CrawledPage) -> None:
        crawled_count[0] += 1
        progress = min(34, 5 + int(crawled_count[0] / max(1, max_pages) * 29))
        await emit(job_id, SSEEventType.PAGE_CRAWLED, {
            "url": page.url,
            "status": page.status_code,
            "word_count": page.word_count,
            "load_time_ms": page.load_time_ms,
            "progress": progress,
        })

    crawl_result = await crawler_svc.crawl(url, max_pages=max_pages, depth=depth, on_page_crawled=on_page)

    # Persist crawled pages
    for page in crawl_result.pages:
        db.add(DBCrawledPage(
            id=str(uuid.uuid4()),
            job_id=job_id,
            url=page.url,
            status_code=page.status_code,
            content_type=page.content_type,
            html_size=len(page.html),
            word_count=page.word_count,
            depth=page.depth,
            load_time_ms=page.load_time_ms,
        ))
    await db.commit()

    await emit(job_id, SSEEventType.STAGE_END, {
        "stage": "crawling",
        "pages_crawled": len(crawl_result.pages),
        "duration_ms": crawl_result.duration_ms,
        "progress": 35,
    })

    # ── Stage 2: Technical SEO ───────────────────────────────────
    job.status = "analyzing"
    job.progress = 35
    await db.commit()

    await emit(job_id, SSEEventType.STAGE_START, {"stage": "technical_seo", "message": "Analyzing technical SEO...", "progress": 35})

    loop = asyncio.get_event_loop()
    tech_result = await loop.run_in_executor(
        _executor, technical_seo.analyze_technical_seo, crawl_result
    )

    # Emit critical issues immediately
    for issue in tech_result.get("issues", []):
        if issue.get("severity") in ("critical", "high"):
            await emit(job_id, SSEEventType.ISSUE_FOUND, {
                "severity": issue["severity"],
                "category": issue["category"],
                "title": issue["title"],
                "url": issue.get("affected_url"),
                "progress": 40,
            })

    await emit(job_id, SSEEventType.SCORE_READY, {"dimension": "technical_seo", "progress": 50})

    # ── Stage 3: Parallel analysis ───────────────────────────────
    await emit(job_id, SSEEventType.STAGE_START, {"stage": "parallel_analysis", "message": "Running parallel analysis...", "progress": 50})

    async def run_ai_readiness():
        result = await loop.run_in_executor(_executor, ai_readiness.analyze_ai_readiness, crawl_result)
        await emit(job_id, SSEEventType.SCORE_READY, {"dimension": "ai_readiness", "progress": 58})
        return result

    async def run_content():
        result = await loop.run_in_executor(_executor, content_quality.analyze_content_quality, crawl_result)
        await emit(job_id, SSEEventType.SCORE_READY, {"dimension": "content_quality", "progress": 62})
        return result

    async def run_eeat():
        result = await loop.run_in_executor(_executor, eeat.analyze_eeat, crawl_result)
        await emit(job_id, SSEEventType.SCORE_READY, {"dimension": "eeat", "progress": 65})
        return result

    async def run_performance():
        if not include_performance:
            return {"mobile_score": 0, "desktop_score": 0, "issues": [], "highlights": [], "raw": {}}
        result = await perf_svc.analyze_performance(url)
        await emit(job_id, SSEEventType.SCORE_READY, {"dimension": "performance", "progress": 70})
        return result

    ai_result, content_result, eeat_result, perf_result = await asyncio.gather(
        run_ai_readiness(), run_content(), run_eeat(), run_performance()
    )

    # ── Stage 4: Scoring ─────────────────────────────────────────
    job.status = "scoring"
    job.progress = 70
    await db.commit()

    await emit(job_id, SSEEventType.STAGE_START, {"stage": "scoring", "progress": 70})

    score_card = scorer.calculate_scores(tech_result, content_result, ai_result, perf_result, eeat_result)

    scores_dict = {
        "technical_seo": score_card.technical_seo.score,
        "content_quality": score_card.content_quality.score,
        "ai_readiness": score_card.ai_readiness.score,
        "performance": score_card.performance.score,
        "eeat": score_card.eeat.score,
        "overall": score_card.overall.score,
    }

    await emit(job_id, SSEEventType.SCORE_READY, {
        "dimension": "overall",
        "score": score_card.overall.score,
        "grade": score_card.overall.grade,
        "scores": scores_dict,
        "progress": 75,
    })

    # ── Stage 5: AI Insights ─────────────────────────────────────
    ai_insights: AIInsights | None = None

    if include_ai_insights:
        job.status = "ai_insights"
        job.progress = 75
        await db.commit()

        await emit(job_id, SSEEventType.STAGE_START, {
            "stage": "ai_insights",
            "message": "Generating AI recommendations...",
            "progress": 75,
        })

        insight_progress = [75]

        async def on_tech_chunk(chunk: str):
            insight_progress[0] = min(85, insight_progress[0] + 1)
            await emit(job_id, SSEEventType.AI_CHUNK, {
                "section": "technical",
                "chunk": chunk,
                "progress": insight_progress[0],
            })

        async def on_content_chunk(chunk: str):
            insight_progress[0] = min(93, insight_progress[0] + 1)
            await emit(job_id, SSEEventType.AI_CHUNK, {
                "section": "content",
                "chunk": chunk,
                "progress": insight_progress[0],
            })

        try:
            ai_insights = await asyncio.wait_for(
                claude_ai.generate_insights(
                    url=url,
                    tech_seo=tech_result,
                    content_quality=content_result,
                    ai_readiness=ai_result,
                    performance=perf_result,
                    eeat=eeat_result,
                    scores=scores_dict,
                    on_technical_chunk=on_tech_chunk,
                    on_content_chunk=on_content_chunk,
                ),
                timeout=270,  # 4.5 minutes hard ceiling
            )
        except asyncio.TimeoutError:
            await emit(job_id, SSEEventType.ISSUE_FOUND, {
                "severity": "info",
                "category": "ai",
                "title": "AI insights timed out — analysis complete without recommendations",
                "progress": 93,
            })
        except Exception as e:
            await emit(job_id, SSEEventType.ISSUE_FOUND, {
                "severity": "info",
                "category": "ai",
                "title": f"AI insights unavailable: {str(e)[:80]}",
                "progress": 93,
            })

        await emit(job_id, SSEEventType.STAGE_END, {"stage": "ai_insights", "progress": 95})

    # ── Stage 6: Persist ─────────────────────────────────────────
    results = AnalysisResults(
        job_id=job_id,
        url=url,
        pages_crawled=len(crawl_result.pages),
        crawl_duration_ms=crawl_result.duration_ms,
        scores=score_card,
        technical_seo=tech_result,
        content_quality=content_result,
        ai_readiness=ai_result,
        performance=perf_result,
        eeat=eeat_result,
        ai_insights=ai_insights,
        analyzed_at=datetime.utcnow(),
        cached=False,
    )

    results_json = results.model_dump_json()

    job.status = "complete"
    job.progress = 100
    job.completed_at = datetime.utcnow()
    job.results_json = results_json
    await db.commit()

    # Cache the result
    await cache_svc.set_cached(db, url, json.loads(results_json), scores_dict)

    await emit(job_id, SSEEventType.COMPLETE, {
        "job_id": job_id,
        "scores": scores_dict,
        "grade": score_card.overall.grade,
        "pages_crawled": len(crawl_result.pages),
        "progress": 100,
    })


async def _fail(db: AsyncSession, job_id: str, error_message: str) -> None:
    job = await db.get(AnalysisJob, job_id)
    if job:
        job.status = "failed"
        job.error_message = error_message[:500]
        job.completed_at = datetime.utcnow()
        await db.commit()
    await emit(job_id, SSEEventType.ERROR, {
        "job_id": job_id,
        "message": error_message[:200],
    })
