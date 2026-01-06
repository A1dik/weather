import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog, LogAction, LogEntity, LogLevel


class AuditService:
    """Сервис для работы с аудит логами"""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def write_log(
        self,
        action: LogAction,
        entity: LogEntity,
        level: LogLevel,
        message: str,
        entity_id: uuid.UUID | None = None,
        meta: dict | None = None,
    ) -> AuditLog:
        """Создание записи в аудит логе"""
        log_entry = AuditLog(
            ts=datetime.utcnow(),
            level=level.value,
            action=action.value,
            entity=entity.value,
            entity_id=entity_id,
            message=message,
            meta=meta,
        )
        self.session.add(log_entry)
        await self.session.flush()
        return log_entry

    async def get_log_by_id(self, log_id: int) -> AuditLog | None:
        """Получение лога по ID"""
        result = await self.session.execute(select(AuditLog).where(AuditLog.id == log_id))
        return result.scalar_one_or_none()

    async def get_logs(
        self,
        action: str | None = None,
        entity: str | None = None,
        level: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple[list[AuditLog], int]:
        """Получение списка логов с фильтрацией и пагинацией"""
        query = select(AuditLog)

        if action:
            query = query.where(AuditLog.action == action)
        if entity:
            query = query.where(AuditLog.entity == entity)
        if level:
            query = query.where(AuditLog.level == level)
        if date_from:
            query = query.where(AuditLog.ts >= date_from)
        if date_to:
            query = query.where(AuditLog.ts <= date_to)

        count_query = select(AuditLog.id).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = len(total_result.all())

        query = query.order_by(AuditLog.ts.desc())
        query = query.offset(skip).limit(limit)

        result = await self.session.execute(query)
        logs = list(result.scalars().all())

        return logs, total
