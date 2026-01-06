import logging
from abc import ABC, abstractmethod
from datetime import datetime

from app.core.config import get_settings
from app.core.errors import ProviderResponseError
from app.core.http_client import get_http_client
from app.schemas.weather_snapshot import WeatherSnapshot

logger = logging.getLogger(__name__)
settings = get_settings()


class WeatherProviderInterface(ABC):
    """Интерфейс провайдера погоды"""

    @abstractmethod
    async def get_current_weather(self, latitude: float, longitude: float) -> WeatherSnapshot:
        """Получает текущую погоду для указанных координат"""
        pass


class OpenMeteoProvider(WeatherProviderInterface):
    """Провайдер погоды Open-Meteo"""

    def __init__(self) -> None:
        self._base_url = settings.weather_provider_base_url

    async def get_current_weather(self, latitude: float, longitude: float) -> WeatherSnapshot:
        """Получает текущую погоду от Open-Meteo API"""
        url = f"{self._base_url}/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,surface_pressure,wind_speed_10m",
            "timezone": "auto",
        }

        logger.debug(f"Fetching weather for lat={latitude}, lon={longitude}")

        try:
            data = await get_http_client().get(url, params)
            return self._parse_response(data)

        except Exception as e:
            logger.error(f"Failed to fetch weather for lat={latitude}, lon={longitude}: {e}")
            raise

    def _parse_response(self, data: dict) -> WeatherSnapshot:
        """Парсит ответ от Open-Meteo в WeatherSnapshot"""
        try:
            current = data.get("current", {})

            if not current:
                raise ProviderResponseError("Missing 'current' data in response")

            temperature = current.get("temperature_2m")
            humidity = current.get("relative_humidity_2m")
            pressure = current.get("surface_pressure")
            wind_speed = current.get("wind_speed_10m")
            time_str = current.get("time")

            if any(v is None for v in [temperature, humidity, pressure, wind_speed, time_str]):
                raise ProviderResponseError("Missing required fields in response")

            observed_at = datetime.fromisoformat(time_str.replace("Z", "+00:00"))

            return WeatherSnapshot(
                temperature_c=float(temperature),
                humidity_percent=float(humidity),
                pressure_hpa=float(pressure),
                wind_speed_mps=float(wind_speed),
                observed_at=observed_at,
                source="open-meteo",
            )

        except (KeyError, ValueError, TypeError) as e:
            logger.error(f"Failed to parse Open-Meteo response: {e}")
            raise ProviderResponseError(f"Invalid response format: {e}") from e


weather_provider = OpenMeteoProvider()
