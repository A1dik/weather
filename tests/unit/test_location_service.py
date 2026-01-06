import uuid

import pytest

from app.core.errors import LocationAlreadyExistsError, LocationNotFoundError
from app.schemas.location import LocationCreate, LocationUpdate
from app.services.location_service import LocationService


@pytest.mark.asyncio
async def test_create_location(db_session):
    """Проверяет создание локации"""
    service = LocationService(db_session)
    data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
        timezone="Europe/Moscow",
        is_active=True,
    )

    location = await service.create_location(data)

    assert location.id is not None
    assert location.city == "Moscow"
    assert location.country == "Russia"
    assert location.latitude == 55.7558
    assert location.longitude == 37.6173
    assert location.timezone == "Europe/Moscow"
    assert location.is_active is True


@pytest.mark.asyncio
async def test_create_duplicate_location(db_session):
    """Проверяет, что нельзя создать дубликат локации"""
    service = LocationService(db_session)
    data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
    )

    await service.create_location(data)

    with pytest.raises(LocationAlreadyExistsError):
        await service.create_location(data)


@pytest.mark.asyncio
async def test_get_location_by_id(db_session):
    """Проверяет получение локации по ID"""
    service = LocationService(db_session)
    data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
    )

    created = await service.create_location(data)
    location = await service.get_location_by_id(created.id)

    assert location.id == created.id
    assert location.city == "Moscow"


@pytest.mark.asyncio
async def test_get_location_not_found(db_session):
    """Проверяет ошибку при получении несуществующей локации"""
    service = LocationService(db_session)
    random_id = uuid.uuid4()

    with pytest.raises(LocationNotFoundError):
        await service.get_location_by_id(random_id)


@pytest.mark.asyncio
async def test_get_locations_pagination(db_session):
    """Проверяет пагинацию списка локаций"""
    service = LocationService(db_session)

    for i in range(5):
        data = LocationCreate(
            city=f"City{i}",
            country="Country",
            latitude=50.0 + i,
            longitude=30.0 + i,
        )
        await service.create_location(data)

    locations, total = await service.get_locations(page=1, page_size=3)

    assert len(locations) == 3
    assert total == 5


@pytest.mark.asyncio
async def test_get_locations_filter_active(db_session):
    """Проверяет фильтрацию по is_active"""
    service = LocationService(db_session)

    data1 = LocationCreate(
        city="ActiveCity",
        country="Country",
        latitude=50.0,
        longitude=30.0,
        is_active=True,
    )
    data2 = LocationCreate(
        city="InactiveCity",
        country="Country",
        latitude=51.0,
        longitude=31.0,
        is_active=False,
    )

    await service.create_location(data1)
    loc2 = await service.create_location(data2)

    await service.update_location(loc2.id, LocationUpdate(is_active=False))

    active_locations, total = await service.get_locations(is_active=True)

    assert total == 1
    assert active_locations[0].city == "ActiveCity"


@pytest.mark.asyncio
async def test_update_location(db_session):
    """Проверяет обновление локации"""
    service = LocationService(db_session)
    data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
        is_active=True,
    )

    location = await service.create_location(data)
    update_data = LocationUpdate(is_active=False, timezone="Europe/Moscow")

    updated = await service.update_location(location.id, update_data)

    assert updated.is_active is False
    assert updated.timezone == "Europe/Moscow"


@pytest.mark.asyncio
async def test_delete_location(db_session):
    """Проверяет удаление локации"""
    service = LocationService(db_session)
    data = LocationCreate(
        city="Moscow",
        country="Russia",
        latitude=55.7558,
        longitude=37.6173,
    )

    location = await service.create_location(data)
    await service.delete_location(location.id)

    with pytest.raises(LocationNotFoundError):
        await service.get_location_by_id(location.id)
