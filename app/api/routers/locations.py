from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.deps import get_location_service, verify_api_key
from app.core.errors import LocationNotFoundError
from app.core.limiter import limiter
from app.schemas.location import (
    LocationCreate,
    LocationListResponse,
    LocationResponse,
    LocationUpdate,
)
from app.services.location_service import LocationService

router = APIRouter(prefix="/locations", tags=["locations"])


@router.post(
    "",
    response_model=LocationResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)],
)
@limiter.limit("10/minute")
async def create_location(
    request: Request,
    location: LocationCreate,
    service: LocationService = Depends(get_location_service),
) -> LocationResponse:
    """Создает новую локацию."""
    try:
        created = await service.create_location(location)
        return LocationResponse.model_validate(created)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        ) from e


@router.get("", response_model=LocationListResponse)
@limiter.limit("100/minute")
async def list_locations(
    request: Request,
    is_active: bool | None = Query(None, description="Фильтр по активности"),
    skip: int = Query(0, ge=0, description="Количество пропущенных записей"),
    limit: int = Query(100, ge=1, le=1000, description="Максимальное количество записей"),
    service: LocationService = Depends(get_location_service),
) -> LocationListResponse:
    """Возвращает список локаций с пагинацией и фильтрацией."""
    locations, total = await service.get_locations(
        is_active=is_active,
        skip=skip,
        limit=limit,
    )
    return LocationListResponse(
        locations=[LocationResponse.model_validate(loc) for loc in locations],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{location_id}", response_model=LocationResponse)
@limiter.limit("200/minute")
async def get_location(
    request: Request,
    location_id: UUID,
    service: LocationService = Depends(get_location_service),
) -> LocationResponse:
    """Возвращает локацию по ID."""
    try:
        location = await service.get_location_by_id(location_id)
        return LocationResponse.model_validate(location)
    except LocationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.patch(
    "/{location_id}",
    response_model=LocationResponse,
    dependencies=[Depends(verify_api_key)],
)
@limiter.limit("10/minute")
async def update_location(
    request: Request,
    location_id: UUID,
    update_data: LocationUpdate,
    service: LocationService = Depends(get_location_service),
) -> LocationResponse:
    """Обновляет данные локации."""
    try:
        updated = await service.update_location(location_id, update_data)
        return LocationResponse.model_validate(updated)
    except LocationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        ) from e


@router.delete(
    "/{location_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_api_key)],
)
@limiter.limit("10/minute")
async def delete_location(
    request: Request,
    location_id: UUID,
    service: LocationService = Depends(get_location_service),
) -> None:
    """Удаляет локацию."""
    try:
        await service.delete_location(location_id)
    except LocationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
