import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.routers import health, locations, logs, weather
from app.core.config import get_settings
from app.core.errors import (
    LocationNotFoundError,
    ProviderUnavailableError,
    WeatherServiceError,
)
from app.core.http_client import get_http_client
from app.core.limiter import limiter
from app.core.logging import setup_logging
from app.core.middleware import RequestLoggingMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.tasks.scheduler import get_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Управление жизненным циклом приложения."""
    settings = get_settings()
    setup_logging(settings.log_level)

    http_client = get_http_client()
    await http_client.start()

    scheduler = get_scheduler()
    scheduler.start()

    yield

    scheduler.shutdown()
    await http_client.close()


MAX_REQUEST_SIZE = 1024 * 1024


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Ограничивает размер входящих запросов до MAX_REQUEST_SIZE."""

    async def dispatch(self, request: Request, call_next) -> JSONResponse:
        content_length = request.headers.get("content-length")

        if content_length and int(content_length) > MAX_REQUEST_SIZE:
            logger = logging.getLogger(__name__)
            logger.warning(
                f"Request size limit exceeded: {content_length} > {MAX_REQUEST_SIZE}"
            )
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={"detail": "Request body too large"},
            )

        return await call_next(request)


app = FastAPI(
    title="Weather Service API",
    description="Асинхронный микросервис для сбора и управления данными о погоде",
    version="1.0.0",
    lifespan=lifespan,
)

settings = get_settings()
origins = [o.strip() for o in settings.allowed_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins else [],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization", "X-API-Key"],
    max_age=600,
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RequestSizeLimitMiddleware)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.exception_handler(WeatherServiceError)
async def weather_service_error_handler(
    request: Request,
    exc: WeatherServiceError,
) -> JSONResponse:
    """Обработчик кастомных исключений сервиса."""
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR

    if isinstance(exc, LocationNotFoundError):
        status_code = status.HTTP_404_NOT_FOUND
    elif isinstance(exc, ProviderUnavailableError):
        status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exc)},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Обработчик ошибок валидации запросов."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": "Validation error",
            "errors": exc.errors(),
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Обработчик необработанных исключений."""
    import logging

    logger = logging.getLogger(__name__)
    logger.exception("Unhandled exception", exc_info=exc)

    if settings.log_level == "DEBUG":
        content = {"detail": "Internal server error", "message": str(exc)}
    else:
        content = {"detail": "Internal server error"}

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=content,
    )


app.include_router(health.router)
app.include_router(locations.router)
app.include_router(weather.router)
app.include_router(logs.router)


@app.get("/")
async def root() -> dict[str, str]:
    """Корневой эндпоинт с информацией об API."""
    return {
        "message": "Weather Service API",
        "docs": "/docs",
        "health": "/health",
    }
