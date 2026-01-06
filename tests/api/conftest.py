from collections.abc import AsyncGenerator
from datetime import datetime
from unittest.mock import AsyncMock

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.api.deps import get_db_session, verify_api_key
from app.core.http_client import get_http_client
from app.db.base import Base
from app.main import app
from app.models.audit_log import AuditLog  # noqa: F401
from app.models.location import Location  # noqa: F401
from app.models.weather import WeatherObservation  # noqa: F401
from app.schemas.weather_snapshot import WeatherSnapshot
from app.services.weather_provider import WeatherProviderInterface


@pytest_asyncio.fixture(scope="function")
async def test_db_engine():
    """Создает тестовый движок БД"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=NullPool,
        echo=False,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture
async def mock_weather_provider():
    """Создает мок провайдера погоды для API тестов"""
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


@pytest_asyncio.fixture
async def test_client(test_db_engine, mock_weather_provider):
    """Создает тестовый HTTP клиент с моками зависимостей"""

    TestSession = sessionmaker(
        test_db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )

    async def override_get_db_session() -> AsyncGenerator[AsyncSession, None]:
        async with TestSession() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def override_get_http_client():
        return None

    async def override_verify_api_key():
        pass

    app.dependency_overrides[get_db_session] = override_get_db_session
    app.dependency_overrides[get_http_client] = override_get_http_client
    app.dependency_overrides[verify_api_key] = override_verify_api_key

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client

    app.dependency_overrides.clear()
