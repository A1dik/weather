import pytest


@pytest.mark.api
@pytest.mark.asyncio
async def test_health_check(test_client):
    """Проверяет базовый health check"""
    response = await test_client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


@pytest.mark.api
@pytest.mark.asyncio
async def test_ready_check(test_client):
    """Проверяет readiness probe с подключением к БД"""
    response = await test_client.get("/ready")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert "database" in data
    assert data["database"] == "connected"
