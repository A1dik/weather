import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class WeatherBase(BaseModel):
    """Базовая схема погодных данных"""

    temperature_c: float = Field(description="Температура в градусах Цельсия")
    humidity_percent: float | None = Field(None, ge=0, le=100, description="Влажность в процентах")
    pressure_hpa: float | None = Field(None, gt=0, description="Давление в гПа")
    wind_speed_mps: float | None = Field(None, ge=0, description="Скорость ветра в м/с")


class WeatherUpdate(WeatherBase):
    """Схема обновления погодных данных"""

    pass


class WeatherResponse(WeatherBase):
    """Схема ответа с погодными данными"""

    id: uuid.UUID
    location_id: uuid.UUID
    source: str
    observed_at: datetime
    fetched_at: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WeatherWithLocation(BaseModel):
    """Схема погодных данных с информацией о локации"""

    id: uuid.UUID
    location_id: uuid.UUID
    temperature_c: float
    humidity_percent: float | None = None
    pressure_hpa: float | None = None
    wind_speed_mps: float | None = None
    source: str
    observed_at: datetime
    fetched_at: datetime
    created_at: datetime
    updated_at: datetime
    city: str
    country: str

    class Config:
        from_attributes = True


class WeatherListResponse(BaseModel):
    """Схема ответа со списком погодных наблюдений"""

    weather: list[WeatherWithLocation]
    total: int
    skip: int
    limit: int
