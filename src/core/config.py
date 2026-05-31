"""
Конфигурация приложения.

Загружает настройки из переменных окружения или .env файла.
Используется во всех слоях через импорт синглтона `settings`.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Централизованные настройки приложения (12-factor app)."""

    # Подключение к PostgreSQL
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "bakery_user"
    DB_PASS: str = "secret"
    DB_NAME: str = "bakery_db"

    # JWT-аутентификация
    JWT_SECRET: str = "super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60  # Время жизни токена в минутах

    @property
    def database_url(self) -> str:
        """Формирует async DSN для SQLAlchemy (asyncpg драйвер)."""
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASS}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# Синглтон — единственный экземпляр настроек на всё приложение
settings = Settings()
