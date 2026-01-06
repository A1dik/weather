from collections.abc import AsyncGenerator
from datetime import datetime
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.db.base import Base
from app.models.audit_log import AuditLog  # noqa: F401
from app.models.location import Location  # noqa: F401
from app.models.weather import WeatherObservation  # noqa: F401
from app.schemas.weather_snapshot import WeatherSnapshot
from app.services.weather_provider import WeatherProviderInterface


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Создает тестовую сессию БД с новым движком для каждого теста"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=NullPool,
        echo=False,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestSession = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with TestSession() as session:
        try:
            yield session
        finally:
            await session.close()

    await engine.dispose()


@pytest.fixture
def mock_weather_provider():
    """Создает мок провайдера погоды"""
    provider = AsyncMock(spec=WeatherProviderInterface)

    provider.get_current_weather.return_value = WeatherSnapshot(
        temperature_c=15.5,
        humidity_percent=65.0,
        pressure_hpa=1013.25,
        wind_speed_mps=3.5,
        observed_at=datetime(2024, 1, 15, 12, 0, 0),
        source="test-provider",
    )

    return provider
