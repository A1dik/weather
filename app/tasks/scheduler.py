import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class WeatherScheduler:
    """Синглтон для управления планировщиком задач"""

    _instance: "WeatherScheduler | None" = None
    _scheduler: AsyncIOScheduler | None = None

    def __new__(cls) -> "WeatherScheduler":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def start(self) -> None:
        """Запускает планировщик с настроенными задачами"""
        if self._scheduler is not None:
            logger.warning("Scheduler is already running")
            return

        settings = get_settings()
        self._scheduler = AsyncIOScheduler(timezone="UTC")

        from app.tasks.jobs import update_all_weather

        self._scheduler.add_job(
            update_all_weather,
            trigger=IntervalTrigger(seconds=settings.weather_update_interval_seconds),
            id="weather_update_job",
            name="Update weather for all active locations",
            replace_existing=True,
            max_instances=1,
        )

        self._scheduler.start()
        logger.info(
            "Scheduler started",
            extra={
                "interval_seconds": settings.weather_update_interval_seconds,
                "job_id": "weather_update_job",
            },
        )

    def shutdown(self) -> None:
        """Останавливает планировщик"""
        if self._scheduler is None:
            return

        self._scheduler.shutdown(wait=True)
        self._scheduler = None
        logger.info("Scheduler stopped")

    @property
    def is_running(self) -> bool:
        """Проверяет запущен ли планировщик"""
        return self._scheduler is not None and self._scheduler.running


def get_scheduler() -> WeatherScheduler:
    """Возвращает экземпляр планировщика"""
    return WeatherScheduler()
