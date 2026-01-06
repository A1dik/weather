from datetime import datetime

from pydantic import BaseModel, Field


class WeatherSnapshot(BaseModel):
    """Снимок погодных данных от провайдера"""

    temperature_c: float = Field(description="Температура в градусах Цельсия")
    humidity_percent: float = Field(ge=0, le=100, description="Относительная влажность в процентах")
    pressure_hpa: float = Field(gt=0, description="Атмосферное давление в гПа")
    wind_speed_mps: float = Field(ge=0, description="Скорость ветра в м/с")
    observed_at: datetime = Field(description="Время наблюдения от провайдера")
    source: str = Field(description="Источник данных")

    class Config:
        json_schema_extra = {
            "example": {
                "temperature_c": 15.2,
                "humidity_percent": 65.0,
                "pressure_hpa": 1013.25,
                "wind_speed_mps": 3.5,
                "observed_at": "2024-01-15T12:00:00Z",
                "source": "open-meteo",
            }
        }
