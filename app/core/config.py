from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения из переменных окружения"""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: PostgresDsn = Field(
        description="URL подключения к PostgreSQL",
        examples=["postgresql+asyncpg://user:pass@localhost:5432/weather"],
    )

    weather_provider_base_url: str = Field(
        default="https://api.open-meteo.com/v1",
        description="Базовый URL провайдера погоды",
    )

    weather_update_interval_seconds: int = Field(
        default=300,
        ge=60,
        description="Интервал обновления погоды в секундах",
    )

    http_timeout_seconds: int = Field(
        default=5,
        ge=1,
        le=30,
        description="Таймаут HTTP запросов",
    )

    http_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Количество повторных попыток HTTP запросов",
    )

    cb_failure_threshold: int = Field(
        default=5,
        ge=1,
        description="Порог ошибок для размыкания circuit breaker",
    )

    cb_reset_timeout_seconds: int = Field(
        default=30,
        ge=5,
        description="Время до попытки восстановления circuit breaker",
    )

    log_level: str = Field(
        default="INFO",
        description="Уровень логирования",
    )

    api_key: str | None = Field(
        default=None,
        description="API ключ для защиты write-операций",
    )

    max_concurrent_requests: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Максимальное количество параллельных запросов к провайдеру",
    )

    allowed_origins: str = Field(
        default="http://localhost:3000",
        description="Разделенный запятыми список origins для CORS",
    )

    @property
    def async_database_url(self) -> str:
        """Возвращает строку подключения для async engine"""
        return str(self.database_url)


_settings: Settings | None = None


def get_settings() -> Settings:
    """Возвращает глобальный инстанс настроек"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
