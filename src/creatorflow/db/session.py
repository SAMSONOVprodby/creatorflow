from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from creatorflow.core.config import Settings


def create_engine(settings: Settings) -> AsyncEngine:
    if settings.db_password.get_secret_value() == "":
        raise ValueError("Database password must not be empty")
    return create_async_engine(
        url=settings.database_url,
        pool_size=5,
        max_overflow=10,
        pool_timeout=30,
        pool_pre_ping=True,
        echo=False,
    )
