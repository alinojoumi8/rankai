from datetime import datetime
from typing import Literal, Optional, Any
from pydantic import BaseModel, HttpUrl, Field
from rankai.schemas.scores import ScoreCard, ActionItem


class AnalysisRequest(BaseModel):
    url: HttpUrl
    max_pages: int = Field(default=10, ge=1, le=50)
    depth: int = Field(default=2, ge=1, le=3)
    include_performance: bool = True
    include_ai_insights: bool = True


class AnalysisJobCreated(BaseModel):
    job_id: str
    status: str
    url: str
    estimated_seconds: int
    stream_url: str
    created_at: datetime


class AIInsights(BaseModel):
    technical_narrative: str
    content_narrative: str
    action_plan: list[ActionItem]
    generated_at: datetime
    model: str


class AnalysisResults(BaseModel):
    job_id: str
    url: str
    pages_crawled: int
    crawl_duration_ms: int
    scores: ScoreCard
    technical_seo: dict[str, Any]
    content_quality: dict[str, Any]
    ai_readiness: dict[str, Any]
    performance: dict[str, Any]
    eeat: dict[str, Any]
    ai_insights: Optional[AIInsights] = None
    analyzed_at: datetime
    cached: bool = False


class JobStatus(BaseModel):
    job_id: str
    url: str
    status: Literal["queued", "crawling", "analyzing", "scoring", "ai_insights", "complete", "failed"]
    progress: int
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    results: Optional[AnalysisResults] = None
    cached: bool = False
    cache_age_minutes: Optional[int] = None


class JobSummary(BaseModel):
    job_id: str
    url: str
    status: str
    progress: int
    overall_score: Optional[int] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    cached: bool = False


class JobListResponse(BaseModel):
    jobs: list[JobSummary]
    total: int
    limit: int
    offset: int
