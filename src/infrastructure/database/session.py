"""
Infrastructure Layer — Database Session.

Async engine и session factory для SQLAlchemy 2.0.
get_session() — FastAPI dependency, предоставляет сессию на время запроса.
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.core.config import settings

# Async engine — пул соединений к PostgreSQL (asyncpg драйвер)
engine = create_async_engine(settings.database_url, echo=False, pool_size=10)

# Фабрика сессий — создаёт AsyncSession с отключённым expire_on_commit
# (чтобы атрибуты оставались доступны после commit без дополнительных запросов)
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_session() -> AsyncSession:  # type: ignore[misc]
    """
    FastAPI Dependency — предоставляет сессию БД на время обработки запроса.
    Автоматически закрывает сессию после завершения (async context manager).
    """
    async with async_session_factory() as session:
        yield session
