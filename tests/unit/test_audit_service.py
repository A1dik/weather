import uuid
from datetime import datetime, timedelta

import pytest

from app.models.audit_log import LogAction, LogEntity, LogLevel
from app.schemas.audit_log import AuditLogFilter
from app.services.audit_service import AuditService


@pytest.mark.asyncio
async def test_write_log(db_session):
    """Проверяет создание записи в аудит логе"""
    service = AuditService(db_session)

    log = await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="Test message",
        entity_id=uuid.uuid4(),
        meta={"test": "data"},
    )

    assert log.id is not None
    assert log.action == LogAction.CREATE.value
    assert log.entity == LogEntity.LOCATION.value
    assert log.level == LogLevel.INFO.value
    assert log.message == "Test message"
    assert log.meta == {"test": "data"}


@pytest.mark.asyncio
async def test_get_log_by_id(db_session):
    """Проверяет получение лога по ID"""
    service = AuditService(db_session)

    created_log = await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="Test message",
    )

    log = await service.get_log_by_id(created_log.id)

    assert log is not None
    assert log.id == created_log.id
    assert log.message == "Test message"


@pytest.mark.asyncio
async def test_get_log_not_found(db_session):
    """Проверяет получение несуществующего лога"""
    service = AuditService(db_session)

    log = await service.get_log_by_id(999999)

    assert log is None


@pytest.mark.asyncio
async def test_get_logs_pagination(db_session):
    """Проверяет пагинацию логов"""
    service = AuditService(db_session)

    for i in range(5):
        await service.write_log(
            action=LogAction.CREATE,
            entity=LogEntity.LOCATION,
            level=LogLevel.INFO,
            message=f"Message {i}",
        )

    logs, total = await service.get_logs(page=1, page_size=3)

    assert len(logs) == 3
    assert total == 5


@pytest.mark.asyncio
async def test_get_logs_filter_action(db_session):
    """Проверяет фильтрацию логов по действию"""
    service = AuditService(db_session)

    await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="Create message",
    )
    await service.write_log(
        action=LogAction.UPDATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="Update message",
    )

    filters = AuditLogFilter(action=LogAction.CREATE)
    logs, total = await service.get_logs(filters=filters)

    assert total == 1
    assert logs[0].action == LogAction.CREATE.value


@pytest.mark.asyncio
async def test_get_logs_filter_entity(db_session):
    """Проверяет фильтрацию логов по сущности"""
    service = AuditService(db_session)

    await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="Location message",
    )
    await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.WEATHER,
        level=LogLevel.INFO,
        message="Weather message",
    )

    filters = AuditLogFilter(entity=LogEntity.WEATHER)
    logs, total = await service.get_logs(filters=filters)

    assert total == 1
    assert logs[0].entity == LogEntity.WEATHER.value


@pytest.mark.asyncio
async def test_get_logs_filter_level(db_session):
    """Проверяет фильтрацию логов по уровню"""
    service = AuditService(db_session)

    await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="Info message",
    )
    await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.ERROR,
        message="Error message",
    )

    filters = AuditLogFilter(level=LogLevel.ERROR)
    logs, total = await service.get_logs(filters=filters)

    assert total == 1
    assert logs[0].level == LogLevel.ERROR.value


@pytest.mark.asyncio
async def test_get_logs_filter_date_range(db_session):
    """Проверяет фильтрацию логов по диапазону дат"""
    service = AuditService(db_session)

    await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="Old message",
    )

    now = datetime.utcnow()
    filters = AuditLogFilter(
        date_from=now - timedelta(hours=1),
        date_to=now + timedelta(hours=1),
    )
    logs, total = await service.get_logs(filters=filters)

    assert total >= 1


@pytest.mark.asyncio
async def test_get_logs_ordered_by_timestamp_desc(db_session):
    """Проверяет сортировку логов по времени (новые первые)"""
    service = AuditService(db_session)

    await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="First message",
    )
    await service.write_log(
        action=LogAction.CREATE,
        entity=LogEntity.LOCATION,
        level=LogLevel.INFO,
        message="Second message",
    )

    logs, _ = await service.get_logs(page=1, page_size=10)

    assert logs[0].message == "Second message"
    assert logs[1].message == "First message"
