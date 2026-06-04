from typing import Literal, Optional
from pydantic import BaseModel


class IssueItem(BaseModel):
    id: str
    severity: Literal["critical", "high", "medium", "low", "info"]
    category: str
    title: str
    description: str
    affected_url: Optional[str] = None
    recommended_fix: Optional[str] = None
    code_example: Optional[str] = None


class DimensionScore(BaseModel):
    score: int
    grade: str
    label: str
    issues: list[IssueItem] = []
    highlights: list[str] = []


class ScoreCard(BaseModel):
    overall: DimensionScore
    technical_seo: DimensionScore
    content_quality: DimensionScore
    ai_readiness: DimensionScore
    performance: DimensionScore
    eeat: DimensionScore


class ActionItem(BaseModel):
    priority: int
    impact: Literal["high", "medium", "low"]
    effort: Literal["low", "medium", "high"]
    category: str
    title: str
    description: str
    code_example: Optional[str] = None
