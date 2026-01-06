from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.deps import get_audit_service
from app.core.limiter import limiter
from app.schemas.audit_log import (
    AuditLogAction,
    AuditLogEntity,
    AuditLogLevel,
    AuditLogListResponse,
    AuditLogResponse,
)
from app.services.audit_service import AuditService

router = APIRouter(prefix="/logs", tags=["audit_logs"])


@router.get("", response_model=AuditLogListResponse)
@limiter.limit("100/minute")
async def list_logs(
    request: Request,
    action: AuditLogAction | None = Query(None, description="Фильтр по типу действия"),
    entity: AuditLogEntity | None = Query(None, description="Фильтр по типу сущности"),
    level: AuditLogLevel | None = Query(None, description="Фильтр по уровню лога"),
    date_from: datetime | None = Query(None, description="Начальная дата"),
    date_to: datetime | None = Query(None, description="Конечная дата"),
    skip: int = Query(0, ge=0, description="Количество пропущенных записей"),
    limit: int = Query(100, ge=1, le=1000, description="Максимальное количество записей"),
    service: AuditService = Depends(get_audit_service),
) -> AuditLogListResponse:
    """Возвращает список аудит логов с фильтрацией и пагинацией."""
    logs, total = await service.get_logs(
        action=action.value if action else None,
        entity=entity.value if entity else None,
        level=level.value if level else None,
        date_from=date_from,
        date_to=date_to,
        skip=skip,
        limit=limit,
    )
    return AuditLogListResponse(
        logs=[AuditLogResponse.model_validate(log) for log in logs],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{log_id}", response_model=AuditLogResponse)
@limiter.limit("200/minute")
async def get_log(
    request: Request,
    log_id: int,
    service: AuditService = Depends(get_audit_service),
) -> AuditLogResponse:
    """Возвращает конкретную запись лога по ID."""
    log = await service.get_log_by_id(log_id)
    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Log entry {log_id} not found",
        )
    return AuditLogResponse.model_validate(log)
