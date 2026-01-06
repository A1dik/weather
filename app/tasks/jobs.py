import asyncio
import logging
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import ProviderUnavailableError
from app.db.session import async_session_factory
from app.models.audit_log import LogAction, LogEntity, LogLevel
from app.models.location import Location
from app.services.audit_service import AuditService
from app.services.weather_provider import OpenMeteoProvider
from app.services.weather_service import WeatherService

logger = logging.getLogger(__name__)


async def update_all_weather() -> None:
    """Обновление погодных данных для всех активных локаций"""
    start_time = datetime.utcnow()
    settings = get_settings()

    logger.info("Starting scheduled weather update job", extra={"started_at": start_time.isoformat()})

    async with async_session_factory() as session:
        audit_service = AuditService(session)

        try:
            await _acquire_advisory_lock(session)
        except Exception as e:
            logger.warning(f"Could not acquire advisory lock: {e}. Another instance may be running.")
            await audit_service.write_log(
                action=LogAction.SCHEDULER_RUN,
                entity=LogEntity.WEATHER,
                level=LogLevel.WARN,
                message="Пропуск обновления: не удалось получить блокировку",
                meta={"error": str(e)},
            )
            return

        try:
            locations = await _get_active_locations(session)

            if not locations:
                logger.info("No active locations to update")
                return

            logger.info(f"Found {len(locations)} active locations to update")

            results = await _update_locations_with_concurrency(
                session, locations, settings.max_concurrent_requests
            )

            success_count = sum(1 for r in results if r["success"])
            failure_count = len(results) - success_count
            duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

            logger.info(
                "Scheduled weather update job completed",
                extra={
                    "total": len(locations),
                    "success": success_count,
                    "failed": failure_count,
                    "duration_ms": duration_ms,
                },
            )

            await audit_service.write_log(
                action=LogAction.SCHEDULER_RUN,
                entity=LogEntity.WEATHER,
                level=LogLevel.INFO,
                message=f"Выполнено обновление погоды: успешно {success_count}, неудачно {failure_count}",
                meta={
                    "total": len(locations),
                    "success": success_count,
                    "failed": failure_count,
                    "duration_ms": duration_ms,
                    "failures": [r for r in results if not r["success"]],
                },
            )

        except Exception as e:
            logger.exception("Unexpected error in scheduled weather update job")
            await audit_service.write_log(
                action=LogAction.SCHEDULER_RUN,
                entity=LogEntity.WEATHER,
                level=LogLevel.ERROR,
                message=f"Ошибка при обновлении погоды: {str(e)}",
                meta={"error": str(e), "error_type": type(e).__name__},
            )
        finally:
            await _release_advisory_lock(session)


async def _acquire_advisory_lock(session: AsyncSession) -> None:
    """Получение PostgreSQL advisory lock для предотвращения параллельного выполнения"""
    lock_id = abs(hash("weather_update_job")) % (2**31)
    result = await session.execute(
        text("SELECT pg_try_advisory_lock(:lock_id)"),
        {"lock_id": lock_id}
    )
    acquired = result.scalar()

    if not acquired:
        raise RuntimeError(f"Failed to acquire advisory lock {lock_id}")

    logger.debug(f"Acquired advisory lock {lock_id}")


async def _release_advisory_lock(session: AsyncSession) -> None:
    """Освобождение PostgreSQL advisory lock"""
    lock_id = abs(hash("weather_update_job")) % (2**31)
    await session.execute(
        text("SELECT pg_advisory_unlock(:lock_id)"),
        {"lock_id": lock_id}
    )
    logger.debug(f"Released advisory lock {lock_id}")


async def _get_active_locations(session: AsyncSession) -> list[Location]:
    """Получение списка активных локаций"""
    result = await session.execute(
        select(Location).where(Location.is_active).order_by(Location.city)
    )
    return list(result.scalars().all())


async def _update_locations_with_concurrency(
    session: AsyncSession, locations: list[Location], max_concurrent: int
) -> list[dict]:
    """Обновление локаций с ограничением параллелизма"""
    semaphore = asyncio.Semaphore(max_concurrent)
    tasks = [
        _update_single_location(session, location, semaphore) for location in locations
    ]
    return await asyncio.gather(*tasks)


async def _update_single_location(
    session: AsyncSession, location: Location, semaphore: asyncio.Semaphore
) -> dict:
    """Обновление погоды для одной локации"""
    async with semaphore:
        start = datetime.utcnow()
        result = {
            "location_id": str(location.id),
            "city": location.city,
            "country": location.country,
            "success": False,
            "error": None,
        }

        try:
            provider = OpenMeteoProvider()
            weather_service = WeatherService(session, provider)

            snapshot = await provider.get_current_weather(
                location.latitude, location.longitude
            )
            await weather_service.upsert_weather(location.id, snapshot)

            result["success"] = True
            duration_ms = int((datetime.utcnow() - start).total_seconds() * 1000)

            logger.debug(
                f"Updated weather for {location.city}, {location.country}",
                extra={"location_id": str(location.id), "duration_ms": duration_ms},
            )

        except ProviderUnavailableError as e:
            result["error"] = f"Provider unavailable: {str(e)}"
            logger.warning(
                f"Provider unavailable for {location.city}, {location.country}: {e}"
            )
        except Exception as e:
            result["error"] = f"{type(e).__name__}: {str(e)}"
            logger.error(
                f"Failed to update weather for {location.city}, {location.country}",
                exc_info=True,
            )

        return result
