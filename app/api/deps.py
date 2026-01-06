import secrets
from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import async_session_factory
from app.services.audit_service import AuditService
from app.services.location_service import LocationService
from app.services.weather_provider import OpenMeteoProvider, WeatherProviderInterface
from app.services.weather_service import WeatherService


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Создает и возвращает сессию БД для запроса."""
    async with async_session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_weather_provider() -> WeatherProviderInterface:
    """Возвращает инстанс провайдера погоды."""
    return OpenMeteoProvider()


async def get_audit_service(
    session: AsyncSession = Depends(get_db_session),
) -> AuditService:
    """Создает сервис аудита."""
    return AuditService(session)


async def get_location_service(
    session: AsyncSession = Depends(get_db_session),
) -> LocationService:
    """Создает сервис локаций."""
    return LocationService(session)


async def get_weather_service(
    session: AsyncSession = Depends(get_db_session),
    weather_provider: WeatherProviderInterface = Depends(get_weather_provider),
) -> WeatherService:
    """Создает сервис погоды."""
    return WeatherService(session, weather_provider)


async def verify_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    """Проверяет API ключ для защищенных операций записи."""
    settings = get_settings()

    if settings.api_key is None:
        return

    if x_api_key is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing API key",
        )

    if not secrets.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing API key",
        )
