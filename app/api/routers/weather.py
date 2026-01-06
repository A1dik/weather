from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.deps import get_weather_service, verify_api_key
from app.core.errors import LocationNotFoundError, ProviderUnavailableError
from app.core.limiter import limiter
from app.schemas.weather import (
    WeatherListResponse,
    WeatherResponse,
    WeatherUpdate,
    WeatherWithLocation,
)
from app.services.weather_service import WeatherService

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("", response_model=WeatherListResponse)
@limiter.limit("100/minute")
async def list_weather(
    request: Request,
    skip: int = Query(0, ge=0, description="Количество пропущенных записей"),
    limit: int = Query(100, ge=1, le=1000, description="Максимальное количество записей"),
    service: WeatherService = Depends(get_weather_service),
) -> WeatherListResponse:
    """Возвращает список последних наблюдений по всем локациям."""
    observations, total = await service.get_all_weather(skip=skip, limit=limit)
    weather_list = []
    for obs in observations:
        weather_dict = {
            "id": obs.id,
            "location_id": obs.location_id,
            "temperature_c": obs.temperature_c,
            "humidity_percent": obs.humidity_percent,
            "pressure_hpa": obs.pressure_hpa,
            "wind_speed_mps": obs.wind_speed_mps,
            "source": obs.source,
            "observed_at": obs.observed_at,
            "fetched_at": obs.fetched_at,
            "created_at": obs.created_at,
            "updated_at": obs.updated_at,
            "city": obs.location.city,
            "country": obs.location.country,
        }
        weather_list.append(WeatherWithLocation.model_validate(weather_dict))
    return WeatherListResponse(
        weather=weather_list,
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{location_id}", response_model=WeatherResponse)
@limiter.limit("200/minute")
async def get_weather(
    request: Request,
    location_id: UUID,
    service: WeatherService = Depends(get_weather_service),
) -> WeatherResponse:
    """Возвращает последнее наблюдение погоды для указанной локации."""
    try:
        weather = await service.get_weather_by_location_id(location_id)
        if weather is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No weather data found for location {location_id}",
            )
        return WeatherResponse.model_validate(weather)
    except LocationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e


@router.post(
    "/refresh/{location_id}",
    response_model=WeatherResponse,
    dependencies=[Depends(verify_api_key)],
)
@limiter.limit("10/minute")
async def refresh_weather(
    request: Request,
    location_id: UUID,
    service: WeatherService = Depends(get_weather_service),
) -> WeatherResponse:
    """Принудительно обновляет данные погоды из внешнего источника."""
    try:
        weather = await service.refresh_weather(location_id)
        return WeatherResponse.model_validate(weather)
    except LocationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
    except ProviderUnavailableError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to refresh weather: {str(e)}",
        ) from e


@router.patch(
    "/{location_id}",
    response_model=WeatherResponse,
    dependencies=[Depends(verify_api_key)],
)
@limiter.limit("10/minute")
async def update_weather(
    request: Request,
    location_id: UUID,
    update_data: WeatherUpdate,
    service: WeatherService = Depends(get_weather_service),
) -> WeatherResponse:
    """Ручное обновление данных погоды для локации."""
    try:
        weather = await service.update_weather_manually(location_id, update_data)
        if weather is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No weather data found for location {location_id}",
            )
        return WeatherResponse.model_validate(weather)
    except LocationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        ) from e
