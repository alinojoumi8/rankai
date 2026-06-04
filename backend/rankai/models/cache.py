from datetime import datetime
from sqlalchemy import String, Integer, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from rankai.database import Base


class AnalysisCache(Base):
    __tablename__ = "analysis_cache"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    normalized_url: Mapped[str] = mapped_column(Text, unique=True, nullable=False, index=True)
    results_json: Mapped[str] = mapped_column(Text, nullable=False)
    scores_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    hit_count: Mapped[int] = mapped_column(Integer, default=0)
    last_accessed: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
