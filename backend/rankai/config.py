from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # MiniMax AI
    MINIMAX_API_KEY: str = ""
    MINIMAX_MODEL: str = "MiniMax-M3"
    MINIMAX_MAX_TOKENS: int = 2000

    # Google PageSpeed (optional)
    PAGESPEED_API_KEY: str = ""

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False

    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Crawling
    CRAWLER_MAX_CONCURRENT: int = 5
    CRAWLER_TIMEOUT_SECONDS: int = 15
    CRAWLER_MAX_PAGES_DEFAULT: int = 10
    CRAWLER_MAX_PAGES_LIMIT: int = 50

    # Cache
    CACHE_TTL_HOURS: int = 24
    CACHE_ENABLED: bool = True

    # Rate limiting
    RATE_LIMIT_ANALYZE_PER_HOUR: int = 20

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./rankai.db"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
