import json
import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from rankai.models.cache import AnalysisCache
from rankai.config import get_settings
from rankai.utils.url import normalize_url, url_hash

settings = get_settings()


async def get_cached(db: AsyncSession, url: str) -> dict[str, Any] | None:
    if not settings.CACHE_ENABLED:
        return None
    norm = normalize_url(url)
    stmt = select(AnalysisCache).where(
        AnalysisCache.normalized_url == norm,
        AnalysisCache.expires_at > datetime.utcnow(),
    )
    result = await db.execute(stmt)
    cache_entry = result.scalar_one_or_none()
    if cache_entry:
        cache_entry.hit_count += 1
        cache_entry.last_accessed = datetime.utcnow()
        await db.commit()
        return json.loads(cache_entry.results_json)
    return None


async def set_cached(db: AsyncSession, url: str, results: dict[str, Any], scores: dict[str, Any]) -> None:
    if not settings.CACHE_ENABLED:
        return
    norm = normalize_url(url)
    expires_at = datetime.utcnow() + timedelta(hours=settings.CACHE_TTL_HOURS)

    stmt = select(AnalysisCache).where(AnalysisCache.normalized_url == norm)
    result = await db.execute(stmt)
    existing = result.scalar_one_or_none()

    if existing:
        existing.results_json = json.dumps(results, default=str)
        existing.scores_json = json.dumps(scores, default=str)
        existing.expires_at = expires_at
        existing.created_at = datetime.utcnow()
    else:
        db.add(AnalysisCache(
            id=str(uuid.uuid4()),
            normalized_url=norm,
            results_json=json.dumps(results, default=str),
            scores_json=json.dumps(scores, default=str),
            created_at=datetime.utcnow(),
            expires_at=expires_at,
        ))
    await db.commit()


async def cleanup_expired(db: AsyncSession) -> int:
    stmt = delete(AnalysisCache).where(AnalysisCache.expires_at <= datetime.utcnow())
    result = await db.execute(stmt)
    await db.commit()
    return result.rowcount
