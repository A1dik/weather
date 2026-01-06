import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.errors import WeatherObservationNotFoundError
from app.models.audit_log import LogAction, LogEntity, LogLevel
from app.models.weather import WeatherObservation
from app.schemas.weather import WeatherUpdate
from app.schemas.weather_snapshot import WeatherSnapshot
from app.services.audit_service import AuditService
from app.services.location_service import LocationService
from app.services.weather_provider import WeatherProviderInterface


class WeatherService:
    """Сервис для работы с погодными данными"""

    def __init__(
        self,
        session: AsyncSession,
        provider: WeatherProviderInterface,
    ) -> None:
        self.session = session
        self.provider = provider
        self.audit_service = AuditService(session)
        self.location_service = LocationService(session)

    async def upsert_weather(
        self, location_id: uuid.UUID, snapshot: WeatherSnapshot
    ) -> WeatherObservation:
        """Создание или обновление погодных данных для локации"""
        location = await self.location_service.get_location_by_id(location_id)

        stmt = (
            insert(WeatherObservation)
            .values(
                location_id=location_id,
                temperature_c=snapshot.temperature_c,
                humidity_percent=snapshot.humidity_percent,
                pressure_hpa=snapshot.pressure_hpa,
                wind_speed_mps=snapshot.wind_speed_mps,
                source=snapshot.source,
                observed_at=snapshot.observed_at,
                fetched_at=datetime.utcnow(),
            )
            .on_conflict_do_update(
                index_elements=["location_id"],
                set_={
                    "temperature_c": snapshot.temperature_c,
                    "humidity_percent": snapshot.humidity_percent,
                    "pressure_hpa": snapshot.pressure_hpa,
                    "wind_speed_mps": snapshot.wind_speed_mps,
                    "source": snapshot.source,
                    "observed_at": snapshot.observed_at,
                    "fetched_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow(),
                },
            )
            .returning(WeatherObservation)
        )

        result = await self.session.execute(stmt)
        weather = result.scalar_one()
        await self.session.commit()
        await self.session.refresh(weather)

        action = LogAction.UPDATE if weather.created_at != weather.updated_at else LogAction.CREATE
        message = f"{'Обновлены' if action == LogAction.UPDATE else 'Созданы'} данные о погоде для {location.city}, {location.country}"

        await self.audit_service.write_log(
            action=action,
            entity=LogEntity.WEATHER,
            level=LogLevel.INFO,
            message=message,
            entity_id=weather.id,
            meta={
                "location_id": str(location_id),
                "temperature_c": snapshot.temperature_c,
                "source": snapshot.source,
            },
        )

        return weather

    async def get_weather_by_location_id(
        self, location_id: uuid.UUID
    ) -> WeatherObservation:
        """Получение последних погодных данных по ID локации"""
        result = await self.session.execute(
            select(WeatherObservation)
            .options(joinedload(WeatherObservation.location))
            .where(WeatherObservation.location_id == location_id)
        )
        weather = result.scalar_one_or_none()

        if not weather:
            raise WeatherObservationNotFoundError(
                f"Данные о погоде для локации {location_id} не найдены"
            )

        return weather

    async def get_all_weather(
        self, skip: int = 0, limit: int = 100
    ) -> tuple[list[WeatherObservation], int]:
        """Получение всех последних погодных данных с пагинацией"""
        query = select(WeatherObservation).options(
            joinedload(WeatherObservation.location)
        )

        total_result = await self.session.execute(
            select(func.count()).select_from(query.subquery())
        )
        total = total_result.scalar_one()

        query = query.order_by(WeatherObservation.fetched_at.desc())
        query = query.offset(skip).limit(limit)

        result = await self.session.execute(query)
        weather_list = list(result.scalars().all())

        return weather_list, total

    async def refresh_weather(self, location_id: uuid.UUID) -> WeatherObservation:
        """Принудительное обновление данных о погоде из внешнего API"""
        location = await self.location_service.get_location_by_id(location_id)

        await self.audit_service.write_log(
            action=LogAction.FETCH,
            entity=LogEntity.WEATHER,
            level=LogLevel.INFO,
            message=f"Запрос данных о погоде для {location.city}, {location.country}",
            entity_id=location_id,
            meta={"latitude": location.latitude, "longitude": location.longitude},
        )

        snapshot = await self.provider.get_current_weather(
            location.latitude, location.longitude
        )
        weather = await self.upsert_weather(location_id, snapshot)

        return weather

    async def update_weather_manually(
        self, location_id: uuid.UUID, data: WeatherUpdate
    ) -> WeatherObservation:
        """Ручное обновление погодных данных"""
        weather = await self.get_weather_by_location_id(location_id)

        changes = {}
        if data.temperature_c != weather.temperature_c:
            changes["temperature_c"] = {
                "old": weather.temperature_c,
                "new": data.temperature_c,
            }
            weather.temperature_c = data.temperature_c

        if data.humidity_percent is not None and data.humidity_percent != weather.humidity_percent:
            changes["humidity_percent"] = {
                "old": weather.humidity_percent,
                "new": data.humidity_percent,
            }
            weather.humidity_percent = data.humidity_percent

        if data.pressure_hpa is not None and data.pressure_hpa != weather.pressure_hpa:
            changes["pressure_hpa"] = {
                "old": weather.pressure_hpa,
                "new": data.pressure_hpa,
            }
            weather.pressure_hpa = data.pressure_hpa

        if data.wind_speed_mps is not None and data.wind_speed_mps != weather.wind_speed_mps:
            changes["wind_speed_mps"] = {
                "old": weather.wind_speed_mps,
                "new": data.wind_speed_mps,
            }
            weather.wind_speed_mps = data.wind_speed_mps

        if changes:
            await self.session.commit()
            await self.session.refresh(weather)

            await self.audit_service.write_log(
                action=LogAction.UPDATE,
                entity=LogEntity.WEATHER,
                level=LogLevel.INFO,
                message=f"Ручное обновление данных о погоде для локации {location_id}",
                entity_id=weather.id,
                meta={"changes": changes},
            )

        return weather
