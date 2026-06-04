import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from rankai.config import get_settings
from rankai.database import init_db
from rankai.routers import health, analysis, reports, content, backlinks
from rankai.services.cache import cleanup_expired
from rankai.database import AsyncSessionLocal

settings = get_settings()


async def _periodic_cache_cleanup():
    while True:
        await asyncio.sleep(3600)  # hourly
        try:
            async with AsyncSessionLocal() as db:
                deleted = await cleanup_expired(db)
                if deleted:
                    print(f"[cache] Cleaned up {deleted} expired cache entries")
        except Exception as e:
            print(f"[cache] Cleanup error: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    cleanup_task = asyncio.create_task(_periodic_cache_cleanup())
    yield
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="RankAI API",
    description="AI-powered SEO and AI search readiness analyzer",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1")
app.include_router(analysis.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(content.router, prefix="/api/v1")
app.include_router(backlinks.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {"name": "RankAI API", "version": "1.0.0", "docs": "/api/docs"}
