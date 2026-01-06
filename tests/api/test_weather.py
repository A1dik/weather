import pytest


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_weather_list_empty(test_client):
    """Проверяет получение пустого списка погоды"""
    response = await test_client.get("/weather")

    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 0
    assert len(data["items"]) == 0


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_weather_by_location(test_client, mock_weather_provider):
    """Проверяет получение погоды по локации после refresh"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    location_response = await test_client.post("/locations", json=location_payload)
    location_id = location_response.json()["id"]

    refresh_response = await test_client.post(f"/weather/refresh/{location_id}")
    assert refresh_response.status_code == 200

    response = await test_client.get(f"/weather/{location_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["location_id"] == location_id
    assert data["temperature_c"] == 15.5
    assert data["humidity_percent"] == 65.0
    assert data["pressure_hpa"] == 1013.25
    assert data["wind_speed_mps"] == 3.5
    assert data["source"] == "test-provider"
    assert "observed_at" in data
    assert "fetched_at" in data


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_weather_not_found(test_client):
    """Проверяет 404 при отсутствии данных о погоде"""
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    response = await test_client.get(f"/weather/{fake_uuid}")

    assert response.status_code == 404


@pytest.mark.api
@pytest.mark.asyncio
async def test_refresh_weather(test_client, mock_weather_provider):
    """Проверяет принудительное обновление погоды"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    location_response = await test_client.post("/locations", json=location_payload)
    location_id = location_response.json()["id"]

    response = await test_client.post(f"/weather/refresh/{location_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["location_id"] == location_id
    assert data["temperature_c"] == 15.5
    mock_weather_provider.get_current_weather.assert_called_once_with(
        55.7558,
        37.6173,
    )


@pytest.mark.api
@pytest.mark.asyncio
async def test_refresh_weather_location_not_found(test_client):
    """Проверяет 404 при обновлении погоды для несуществующей локации"""
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    response = await test_client.post(f"/weather/refresh/{fake_uuid}")

    assert response.status_code == 404


@pytest.mark.api
@pytest.mark.asyncio
async def test_update_weather_manually(test_client, mock_weather_provider):
    """Проверяет ручное обновление погодных данных"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    location_response = await test_client.post("/locations", json=location_payload)
    location_id = location_response.json()["id"]

    await test_client.post(f"/weather/refresh/{location_id}")

    update_payload = {
        "temperature_c": 20.0,
        "humidity_percent": 70.0,
        "pressure_hpa": 1015.0,
        "wind_speed_mps": 5.0,
    }
    response = await test_client.patch(
        f"/weather/{location_id}",
        json=update_payload,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["temperature_c"] == 20.0
    assert data["humidity_percent"] == 70.0
    assert data["pressure_hpa"] == 1015.0
    assert data["wind_speed_mps"] == 5.0


@pytest.mark.api
@pytest.mark.asyncio
async def test_update_weather_not_found(test_client):
    """Проверяет 404 при ручном обновлении несуществующей погоды"""
    fake_uuid = "00000000-0000-0000-0000-000000000000"
    update_payload = {
        "temperature_c": 20.0,
    }
    response = await test_client.patch(
        f"/weather/{fake_uuid}",
        json=update_payload,
    )

    assert response.status_code == 404


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_all_weather(test_client, mock_weather_provider):
    """Проверяет получение списка всех погодных наблюдений"""
    for i in range(3):
        location_payload = {
            "city": f"City{i}",
            "country": "Country",
            "latitude": 50.0 + i,
            "longitude": 30.0 + i,
        }
        location_response = await test_client.post(
            "/locations",
            json=location_payload,
        )
        location_id = location_response.json()["id"]
        await test_client.post(f"/weather/refresh/{location_id}")

    response = await test_client.get("/weather")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_weather_pagination(test_client, mock_weather_provider):
    """Проверяет пагинацию списка погоды"""
    for i in range(5):
        location_payload = {
            "city": f"City{i}",
            "country": "Country",
            "latitude": 50.0 + i,
            "longitude": 30.0 + i,
        }
        location_response = await test_client.post(
            "/locations",
            json=location_payload,
        )
        location_id = location_response.json()["id"]
        await test_client.post(f"/weather/refresh/{location_id}")

    response = await test_client.get("/weather?page=1&page_size=2")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
    assert data["page"] == 1
    assert data["page_size"] == 2


@pytest.mark.api
@pytest.mark.asyncio
async def test_integration_scenario(test_client, mock_weather_provider):
    """Проверяет полный сценарий работы с погодой"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
        "timezone": "Europe/Moscow",
        "is_active": True,
    }
    location_response = await test_client.post("/locations", json=location_payload)
    assert location_response.status_code == 201
    location_id = location_response.json()["id"]

    refresh_response = await test_client.post(f"/weather/refresh/{location_id}")
    assert refresh_response.status_code == 200

    get_response = await test_client.get(f"/weather/{location_id}")
    assert get_response.status_code == 200
    weather_data = get_response.json()
    assert weather_data["temperature_c"] == 15.5

    list_response = await test_client.get("/weather")
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1

    logs_response = await test_client.get("/logs")
    assert logs_response.status_code == 200
    logs_data = logs_response.json()
    assert logs_data["total"] > 0
