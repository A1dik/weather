import logging
from typing import Any

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from app.core.circuit_breaker import CircuitBreaker, CircuitBreakerConfig
from app.core.config import get_settings
from app.core.errors import ProviderResponseError, ProviderTimeoutError

logger = logging.getLogger(__name__)
settings = get_settings()


class HTTPClient:
    """Асинхронный HTTP клиент с поддержкой ретраев и circuit breaker"""

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None
        self._circuit_breaker = CircuitBreaker(
            CircuitBreakerConfig(
                failure_threshold=settings.cb_failure_threshold,
                reset_timeout=settings.cb_reset_timeout_seconds,
            )
        )

    async def start(self) -> None:
        """Инициализирует HTTP клиент"""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(settings.http_timeout_seconds),
                headers={"User-Agent": "WeatherService/1.0"},
                follow_redirects=True,
            )
            logger.info("HTTP client started")

    async def close(self) -> None:
        """Закрывает HTTP клиент"""
        if self._client is not None:
            await self._client.aclose()
            self._client = None
            logger.info("HTTP client closed")

    async def get(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Выполняет GET запрос с ретраями через circuit breaker"""
        if self._client is None:
            raise RuntimeError("HTTP client not initialized")

        return await self._circuit_breaker.call(self._get_with_retry, url, params)

    @retry(
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.HTTPStatusError)),
        stop=stop_after_attempt(lambda: settings.http_retries),
        wait=wait_exponential_jitter(initial=1, max=10),
        reraise=True,
    )
    async def _get_with_retry(self, url: str, params: dict[str, Any] | None) -> dict[str, Any]:
        """Выполняет GET запрос с автоматическими ретраями"""
        if self._client is None:
            raise RuntimeError("HTTP client not initialized")

        try:
            response = await self._client.get(url, params=params)
            response.raise_for_status()
            return response.json()

        except httpx.TimeoutException as e:
            logger.warning(f"Request timeout for {url}: {e}")
            raise ProviderTimeoutError(f"Request timeout: {e}") from e

        except httpx.HTTPStatusError as e:
            if e.response.status_code >= 500 or e.response.status_code == 429:
                logger.warning(f"Retryable HTTP error {e.response.status_code} for {url}")
                raise

            logger.error(f"HTTP error {e.response.status_code} for {url}: {e}")
            raise ProviderResponseError(f"HTTP {e.response.status_code}: {e}") from e

        except httpx.RequestError as e:
            logger.error(f"Request error for {url}: {e}")
            raise ProviderResponseError(f"Request failed: {e}") from e

        except Exception as e:
            logger.error(f"Unexpected error for {url}: {e}")
            raise ProviderResponseError(f"Unexpected error: {e}") from e

    @property
    def circuit_breaker(self) -> CircuitBreaker:
        """Возвращает circuit breaker для мониторинга"""
        return self._circuit_breaker


_http_client: HTTPClient | None = None


def get_http_client() -> HTTPClient:
    """Возвращает глобальный инстанс HTTP клиента"""
    global _http_client
    if _http_client is None:
        _http_client = HTTPClient()
    return _http_client
