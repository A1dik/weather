import pytest


@pytest.mark.api
@pytest.mark.asyncio
async def test_create_location(test_client):
    """Проверяет создание локации через API"""
    payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
        "timezone": "Europe/Moscow",
        "is_active": True,
    }

    response = await test_client.post("/locations", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["city"] == "Moscow"
    assert data["country"] == "Russia"
    assert data["latitude"] == 55.7558
    assert data["longitude"] == 37.6173
    assert data["timezone"] == "Europe/Moscow"
    assert data["is_active"] is True
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.api
@pytest.mark.asyncio
async def test_create_location_duplicate(test_client):
    """Проверяет обработку дубликатов локаций"""
    payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }

    response1 = await test_client.post("/locations", json=payload)
    assert response1.status_code == 201

    response2 = await test_client.post("/locations", json=payload)
    assert response2.status_code == 409
    data = response2.json()
    assert "detail" in data


@pytest.mark.api
@pytest.mark.asyncio
async def test_create_location_invalid_coordinates(test_client):
    """Проверяет валидацию координат"""
    payload = {
        "city": "Invalid",
        "country": "Location",
        "latitude": 200.0,
        "longitude": 37.6173,
    }

    response = await test_client.post("/locations", json=payload)
    assert response.status_code == 422


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_location_by_id(test_client):
    """Проверяет получение локации по ID"""
    create_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    create_response = await test_client.post("/locations", json=create_payload)
    location_id = create_response.json()["id"]

    response = await test_client.get(f"/locations/{location_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == location_id
    assert data["city"] == "Moscow"


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_location_not_found(test_client):
    """Проверяет 404 при отсутствии локации"""
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    response = await test_client.get(f"/locations/{fake_uuid}")

    assert response.status_code == 404


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_locations_list(test_client):
    """Проверяет получение списка локаций"""
    for i in range(3):
        payload = {
            "city": f"City{i}",
            "country": "Country",
            "latitude": 50.0 + i,
            "longitude": 30.0 + i,
        }
        await test_client.post("/locations", json=payload)

    response = await test_client.get("/locations")

    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 3
    assert len(data["items"]) == 3


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_locations_pagination(test_client):
    """Проверяет пагинацию списка локаций"""
    for i in range(5):
        payload = {
            "city": f"City{i}",
            "country": "Country",
            "latitude": 50.0 + i,
            "longitude": 30.0 + i,
        }
        await test_client.post("/locations", json=payload)

    response = await test_client.get("/locations?page=1&page_size=2")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
    assert data["page"] == 1
    assert data["page_size"] == 2


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_locations_filter_active(test_client):
    """Проверяет фильтрацию по is_active"""
    active_payload = {
        "city": "ActiveCity",
        "country": "Country",
        "latitude": 50.0,
        "longitude": 30.0,
        "is_active": True,
    }
    inactive_payload = {
        "city": "InactiveCity",
        "country": "Country",
        "latitude": 51.0,
        "longitude": 31.0,
        "is_active": False,
    }

    await test_client.post("/locations", json=active_payload)
    await test_client.post("/locations", json=inactive_payload)

    response = await test_client.get("/locations?is_active=true")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["city"] == "ActiveCity"


@pytest.mark.api
@pytest.mark.asyncio
async def test_update_location(test_client):
    """Проверяет обновление локации"""
    create_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
        "is_active": True,
    }
    create_response = await test_client.post("/locations", json=create_payload)
    location_id = create_response.json()["id"]

    update_payload = {
        "is_active": False,
        "timezone": "Europe/Moscow",
    }
    response = await test_client.patch(
        f"/locations/{location_id}",
        json=update_payload,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["is_active"] is False
    assert data["timezone"] == "Europe/Moscow"


@pytest.mark.api
@pytest.mark.asyncio
async def test_delete_location(test_client):
    """Проверяет удаление локации"""
    create_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    create_response = await test_client.post("/locations", json=create_payload)
    location_id = create_response.json()["id"]

    delete_response = await test_client.delete(f"/locations/{location_id}")
    assert delete_response.status_code == 204

    get_response = await test_client.get(f"/locations/{location_id}")
    assert get_response.status_code == 404
