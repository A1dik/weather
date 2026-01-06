from datetime import datetime

import pytest

from app.core.errors import ProviderResponseError
from app.schemas.weather_snapshot import WeatherSnapshot
from app.services.weather_provider import OpenMeteoProvider


@pytest.fixture
def provider():
    """Создает экземпляр OpenMeteoProvider"""
    return OpenMeteoProvider()


@pytest.fixture
def valid_open_meteo_response():
    """Валидный ответ от Open-Meteo API"""
    return {
        "latitude": 55.75,
        "longitude": 37.62,
        "timezone": "Europe/Moscow",
        "current": {
            "time": "2024-01-15T12:00:00Z",
            "temperature_2m": 15.2,
            "relative_humidity_2m": 65.0,
            "surface_pressure": 1013.25,
            "wind_speed_10m": 3.5,
        },
    }


@pytest.mark.asyncio
async def test_parse_valid_response(provider, valid_open_meteo_response):
    """Проверяет парсинг валидного ответа от Open-Meteo"""
    snapshot = provider._parse_response(valid_open_meteo_response)

    assert isinstance(snapshot, WeatherSnapshot)
    assert snapshot.temperature_c == 15.2
    assert snapshot.humidity_percent == 65.0
    assert snapshot.pressure_hpa == 1013.25
    assert snapshot.wind_speed_mps == 3.5
    assert snapshot.source == "open-meteo"
    assert isinstance(snapshot.observed_at, datetime)


@pytest.mark.asyncio
async def test_parse_missing_current_field(provider):
    """Проверяет обработку ответа без поля current"""
    response = {"latitude": 55.75, "longitude": 37.62}

    with pytest.raises(ProviderResponseError) as exc_info:
        provider._parse_response(response)

    assert "Missing 'current' data" in str(exc_info.value)


@pytest.mark.asyncio
async def test_parse_missing_required_fields(provider):
    """Проверяет обработку ответа с отсутствующими полями"""
    response = {
        "current": {
            "time": "2024-01-15T12:00:00Z",
            "temperature_2m": 15.2,
        }
    }

    with pytest.raises(ProviderResponseError) as exc_info:
        provider._parse_response(response)

    assert "Missing required fields" in str(exc_info.value)


@pytest.mark.asyncio
async def test_parse_invalid_data_types(provider):
    """Проверяет обработку невалидных типов данных"""
    response = {
        "current": {
            "time": "2024-01-15T12:00:00Z",
            "temperature_2m": "invalid",
            "relative_humidity_2m": 65.0,
            "surface_pressure": 1013.25,
            "wind_speed_10m": 3.5,
        }
    }

    with pytest.raises(ProviderResponseError) as exc_info:
        provider._parse_response(response)

    assert "Invalid response format" in str(exc_info.value)




@pytest.mark.asyncio
async def test_weather_snapshot_validation():
    """Проверяет валидацию полей WeatherSnapshot"""
    with pytest.raises(ValueError):
        WeatherSnapshot(
            temperature_c=15.2,
            humidity_percent=150.0,
            pressure_hpa=1013.25,
            wind_speed_mps=3.5,
            observed_at=datetime.now(),
            source="test",
        )

    with pytest.raises(ValueError):
        WeatherSnapshot(
            temperature_c=15.2,
            humidity_percent=65.0,
            pressure_hpa=-10,
            wind_speed_mps=3.5,
            observed_at=datetime.now(),
            source="test",
        )

    with pytest.raises(ValueError):
        WeatherSnapshot(
            temperature_c=15.2,
            humidity_percent=65.0,
            pressure_hpa=1013.25,
            wind_speed_mps=-5,
            observed_at=datetime.now(),
            source="test",
        )
