import pytest


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_logs_empty(test_client):
    """Проверяет получение пустого списка логов"""
    response = await test_client.get("/logs")

    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] == 0
    assert len(data["items"]) == 0


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_logs_after_operations(test_client):
    """Проверяет создание логов после операций с локациями"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    await test_client.post("/locations", json=location_payload)

    response = await test_client.get("/logs")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] > 0
    assert len(data["items"]) > 0

    first_log = data["items"][0]
    assert "id" in first_log
    assert "ts" in first_log
    assert "level" in first_log
    assert "action" in first_log
    assert "entity" in first_log
    assert "message" in first_log


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_log_by_id(test_client):
    """Проверяет получение конкретного лога по ID"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    await test_client.post("/locations", json=location_payload)

    logs_response = await test_client.get("/logs")
    log_id = logs_response.json()["items"][0]["id"]

    response = await test_client.get(f"/logs/{log_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == log_id


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_log_not_found(test_client):
    """Проверяет 404 при отсутствии лога"""
    response = await test_client.get("/logs/999999")

    assert response.status_code == 404


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_logs_pagination(test_client):
    """Проверяет пагинацию логов"""
    for i in range(5):
        location_payload = {
            "city": f"City{i}",
            "country": "Country",
            "latitude": 50.0 + i,
            "longitude": 30.0 + i,
        }
        await test_client.post("/locations", json=location_payload)

    response = await test_client.get("/logs?page=1&page_size=3")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 5
    assert len(data["items"]) == 3
    assert data["page"] == 1
    assert data["page_size"] == 3


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_logs_filter_action(test_client):
    """Проверяет фильтрацию логов по действию"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    create_response = await test_client.post("/locations", json=location_payload)
    location_id = create_response.json()["id"]

    update_payload = {"is_active": False}
    await test_client.patch(f"/locations/{location_id}", json=update_payload)

    response = await test_client.get("/logs?action=CREATE")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    for log in data["items"]:
        assert log["action"] == "CREATE"


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_logs_filter_entity(test_client, mock_weather_provider):
    """Проверяет фильтрацию логов по сущности"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    location_response = await test_client.post("/locations", json=location_payload)
    location_id = location_response.json()["id"]

    await test_client.post(f"/weather/refresh/{location_id}")

    response = await test_client.get("/logs?entity=WEATHER")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    for log in data["items"]:
        assert log["entity"] == "WEATHER"


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_logs_filter_level(test_client):
    """Проверяет фильтрацию логов по уровню"""
    location_payload = {
        "city": "Moscow",
        "country": "Russia",
        "latitude": 55.7558,
        "longitude": 37.6173,
    }
    await test_client.post("/locations", json=location_payload)

    response = await test_client.get("/logs?level=INFO")

    assert response.status_code == 200
    data = response.json()
    for log in data["items"]:
        assert log["level"] == "INFO"


@pytest.mark.api
@pytest.mark.asyncio
async def test_get_logs_ordered_desc(test_client):
    """Проверяет сортировку логов по времени"""
    for i in range(3):
        location_payload = {
            "city": f"City{i}",
            "country": "Country",
            "latitude": 50.0 + i,
            "longitude": 30.0 + i,
        }
        await test_client.post("/locations", json=location_payload)

    response = await test_client.get("/logs")

    assert response.status_code == 200
    data = response.json()
    logs = data["items"]

    for i in range(len(logs) - 1):
        assert logs[i]["ts"] >= logs[i + 1]["ts"]
