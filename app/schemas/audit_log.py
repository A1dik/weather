import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.audit_log import LogAction, LogEntity, LogLevel

AuditLogAction = LogAction
AuditLogEntity = LogEntity
AuditLogLevel = LogLevel


class AuditLogResponse(BaseModel):
    """Схема ответа с данными аудит лога"""

    id: int
    ts: datetime
    level: LogLevel
    action: LogAction
    entity: LogEntity
    entity_id: uuid.UUID | None
    message: str
    meta: dict | None

    class Config:
        from_attributes = True


class AuditLogListResponse(BaseModel):
    """Схема ответа со списком логов"""

    logs: list[AuditLogResponse]
    total: int
    skip: int
    limit: int


class AuditLogFilter(BaseModel):
    """Схема фильтра для логов"""

    action: LogAction | None = Field(None, description="Фильтр по действию")
    entity: LogEntity | None = Field(None, description="Фильтр по сущности")
    level: LogLevel | None = Field(None, description="Фильтр по уровню")
    date_from: datetime | None = Field(None, description="Начальная дата")
    date_to: datetime | None = Field(None, description="Конечная дата")
