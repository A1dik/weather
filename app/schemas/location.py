import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class LocationBase(BaseModel):
    """Базовая схема локации"""

    city: str = Field(min_length=1, max_length=100, description="Название города")
    country: str = Field(min_length=1, max_length=100, description="Страна")
    latitude: float = Field(
        ...,
        ge=-90.0,
        le=90.0,
        description="Широта от -90 до 90 градусов",
    )
    longitude: float = Field(
        ...,
        ge=-180.0,
        le=180.0,
        description="Долгота от -180 до 180 градусов",
    )
    timezone: str | None = Field(None, max_length=50, description="Часовой пояс")

    @field_validator("city", "country")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        """Проверка на пустую строку"""
        if not v.strip():
            raise ValueError("Поле не должно быть пустым")
        return v.strip()


class LocationCreate(LocationBase):
    """Схема создания локации"""

    is_active: bool = Field(default=True, description="Активна ли локация")


class LocationUpdate(BaseModel):
    """Схема обновления локации"""

    is_active: bool | None = Field(None, description="Активна ли локация")
    timezone: str | None = Field(None, max_length=50, description="Часовой пояс")


class LocationResponse(LocationBase):
    """Схема ответа с данными локации"""

    id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class LocationListResponse(BaseModel):
    """Схема ответа со списком локаций"""

    locations: list[LocationResponse]
    total: int
    skip: int
    limit: int
