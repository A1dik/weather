import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, TypeVar

from app.core.errors import ProviderUnavailableError

T = TypeVar("T")


class CircuitState(str, Enum):
    """Состояния circuit breaker"""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreakerConfig:
    """Конфигурация circuit breaker"""

    failure_threshold: int
    reset_timeout: int


class CircuitBreaker:
    """Circuit breaker для защиты от каскадных сбоев при обращении к внешним сервисам"""

    def __init__(self, config: CircuitBreakerConfig) -> None:
        self._config = config
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: datetime | None = None
        self._lock = asyncio.Lock()

    @property
    def state(self) -> CircuitState:
        """Возвращает текущее состояние"""
        return self._state

    @property
    def failure_count(self) -> int:
        """Возвращает счетчик ошибок"""
        return self._failure_count

    async def call(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> T:
        """Выполняет функцию через circuit breaker"""
        async with self._lock:
            await self._check_state()

            if self._state == CircuitState.OPEN:
                raise ProviderUnavailableError("Circuit breaker is open, service unavailable")

        try:
            result = await func(*args, **kwargs)
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure()
            raise e

    async def _check_state(self) -> None:
        """Проверяет необходимость перехода из OPEN в HALF_OPEN"""
        if self._state == CircuitState.OPEN and self._last_failure_time:
            elapsed = datetime.now() - self._last_failure_time
            if elapsed >= timedelta(seconds=self._config.reset_timeout):
                self._state = CircuitState.HALF_OPEN
                self._failure_count = 0

    async def _on_success(self) -> None:
        """Обрабатывает успешное выполнение"""
        async with self._lock:
            self._failure_count = 0
            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.CLOSED

    async def _on_failure(self) -> None:
        """Обрабатывает ошибку выполнения"""
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = datetime.now()

            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.OPEN
            elif self._failure_count >= self._config.failure_threshold:
                self._state = CircuitState.OPEN

    def reset(self) -> None:
        """Сбрасывает состояние circuit breaker"""
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time = None
