import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import JSON, DateTime, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LogLevel(str, Enum):
    """Уровни логирования"""

    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"


class LogAction(str, Enum):
    """Типы действий в аудит логе"""

    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    FETCH = "FETCH"
    REFRESH = "REFRESH"
    SCHEDULER_RUN = "SCHEDULER_RUN"


class LogEntity(str, Enum):
    """Типы сущностей"""

    LOCATION = "location"
    WEATHER = "weather"


class AuditLog(Base):
    """Модель аудит лога для отслеживания действий"""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    level: Mapped[str] = mapped_column(String(10), nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    entity: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    message: Mapped[str] = mapped_column(Text, nullable=False)
    meta: Mapped[dict | None] = mapped_column(JSON)

    __table_args__ = (
        Index("ix_audit_log_ts", "ts"),
        Index("ix_audit_log_action", "action"),
        Index("ix_audit_log_entity", "entity"),
        Index("ix_audit_log_level", "level"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog(action={self.action}, entity={self.entity})>"
