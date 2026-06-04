import uvicorn
from rankai.config import get_settings

if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(
        "rankai.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info",
    )
