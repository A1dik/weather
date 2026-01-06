import uuid
from datetime import datetime

import pytest

from app.core.errors import WeatherObservationNotFoundError
from app.schemas.location import LocationCreate
from app.schemas.weather import WeatherUpdate
from app.schemas.weather_snapshot import WeatherSnapshot
from app.services.location_service import LocationService
from app.services.weather_service import WeatherService


@pytest.mark.asyncio
async def test_upsert_weather_create(db_session, mock_weather_provider):
    """Проверяет создание новой записи о погоде"""
    location_service = LocationService(db_session)
    weather_service = WeatherService(db_session, mock_weather_provider)

    location_data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
    )
    location = await location_service.create_location(location_data)

    snapshot = WeatherSnapshot(
        temperature_c=15.5,
        humidity_percent=65.0,
        pressure_hpa=1013.25,
        wind_speed_mps=3.5,
        observed_at=datetime(2024, 1, 15, 12, 0, 0),
        source="test-provider",
    )

    weather = await weather_service.upsert_weather(location.id, snapshot)

    assert weather.location_id == location.id
    assert weather.temperature_c == 15.5
    assert weather.humidity_percent == 65.0
    assert weather.pressure_hpa == 1013.25
    assert weather.wind_speed_mps == 3.5
    assert weather.source == "test-provider"


@pytest.mark.asyncio
async def test_upsert_weather_update(db_session, mock_weather_provider):
    """Проверяет обновление существующей записи о погоде"""
    location_service = LocationService(db_session)
    weather_service = WeatherService(db_session, mock_weather_provider)

    location_data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
    )
    location = await location_service.create_location(location_data)

    snapshot1 = WeatherSnapshot(
        temperature_c=15.5,
        humidity_percent=65.0,
        pressure_hpa=1013.25,
        wind_speed_mps=3.5,
        observed_at=datetime(2024, 1, 15, 12, 0, 0),
        source="test-provider",
    )
    await weather_service.upsert_weather(location.id, snapshot1)

    snapshot2 = WeatherSnapshot(
        temperature_c=20.0,
        humidity_percent=70.0,
        pressure_hpa=1015.0,
        wind_speed_mps=5.0,
        observed_at=datetime(2024, 1, 15, 13, 0, 0),
        source="test-provider",
    )
    updated_weather = await weather_service.upsert_weather(location.id, snapshot2)

    assert updated_weather.location_id == location.id
    assert updated_weather.temperature_c == 20.0
    assert updated_weather.humidity_percent == 70.0


@pytest.mark.asyncio
async def test_get_weather_by_location_id(db_session, mock_weather_provider):
    """Проверяет получение погоды по ID локации"""
    location_service = LocationService(db_session)
    weather_service = WeatherService(db_session, mock_weather_provider)

    location_data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
    )
    location = await location_service.create_location(location_data)

    snapshot = WeatherSnapshot(
        temperature_c=15.5,
        humidity_percent=65.0,
        pressure_hpa=1013.25,
        wind_speed_mps=3.5,
        observed_at=datetime(2024, 1, 15, 12, 0, 0),
        source="test-provider",
    )
    await weather_service.upsert_weather(location.id, snapshot)

    weather = await weather_service.get_weather_by_location_id(location.id)

    assert weather.location_id == location.id
    assert weather.temperature_c == 15.5


@pytest.mark.asyncio
async def test_get_weather_not_found(db_session, mock_weather_provider):
    """Проверяет ошибку при получении несуществующей погоды"""
    weather_service = WeatherService(db_session, mock_weather_provider)
    random_id = uuid.uuid4()

    with pytest.raises(WeatherObservationNotFoundError):
        await weather_service.get_weather_by_location_id(random_id)


@pytest.mark.asyncio
async def test_get_all_weather(db_session, mock_weather_provider):
    """Проверяет получение всех записей о погоде"""
    location_service = LocationService(db_session)
    weather_service = WeatherService(db_session, mock_weather_provider)

    for i in range(3):
        location_data = LocationCreate(
            city=f"City{i}",
            country="Country",
            latitude=50.0 + i,
            longitude=30.0 + i,
        )
        location = await location_service.create_location(location_data)

        snapshot = WeatherSnapshot(
            temperature_c=15.5 + i,
            humidity_percent=65.0,
            pressure_hpa=1013.25,
            wind_speed_mps=3.5,
            observed_at=datetime(2024, 1, 15, 12, 0, 0),
            source="test-provider",
        )
        await weather_service.upsert_weather(location.id, snapshot)

    weather_list, total = await weather_service.get_all_weather(page=1, page_size=10)

    assert total == 3
    assert len(weather_list) == 3


@pytest.mark.asyncio
async def test_refresh_weather(db_session, mock_weather_provider):
    """Проверяет обновление погоды из внешнего API"""
    location_service = LocationService(db_session)
    weather_service = WeatherService(db_session, mock_weather_provider)

    location_data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
    )
    location = await location_service.create_location(location_data)

    weather = await weather_service.refresh_weather(location.id)

    assert weather.location_id == location.id
    assert weather.temperature_c == 15.5
    mock_weather_provider.get_current_weather.assert_called_once_with(55.7558, 37.6173)


@pytest.mark.asyncio
async def test_update_weather_manually(db_session, mock_weather_provider):
    """Проверяет ручное обновление погодных данных"""
    location_service = LocationService(db_session)
    weather_service = WeatherService(db_session, mock_weather_provider)

    location_data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
    )
    location = await location_service.create_location(location_data)

    snapshot = WeatherSnapshot(
        temperature_c=15.5,
        humidity_percent=65.0,
        pressure_hpa=1013.25,
        wind_speed_mps=3.5,
        observed_at=datetime(2024, 1, 15, 12, 0, 0),
        source="test-provider",
    )
    await weather_service.upsert_weather(location.id, snapshot)

    update_data = WeatherUpdate(
        temperature_c=20.0,
        humidity_percent=70.0,
        pressure_hpa=1015.0,
        wind_speed_mps=5.0,
    )
    updated = await weather_service.update_weather_manually(location.id, update_data)

    assert updated.temperature_c == 20.0
    assert updated.humidity_percent == 70.0
    assert updated.pressure_hpa == 1015.0
    assert updated.wind_speed_mps == 5.0
