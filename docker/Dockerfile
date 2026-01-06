# Multi-stage build для минимизации размера итогового образа
FROM python:3.11-slim as builder

WORKDIR /build

# Копируем только файлы зависимостей для кеширования слоя
COPY requirements.txt .

# Устанавливаем зависимости в отдельную директорию
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# Финальный образ
FROM python:3.11-slim

# Устанавливаем метаданные образа
LABEL maintainer="weather-service"
LABEL description="Asynchronous weather data collection microservice"

# Создаем непривилегированного пользователя для безопасности
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# Копируем установленные зависимости из builder stage
COPY --from=builder /install /usr/local

# Копируем исходный код приложения
COPY app ./app
COPY alembic.ini .
COPY docker/entrypoint.sh /entrypoint.sh

# Устанавливаем права на выполнение entrypoint скрипта
RUN chmod +x /entrypoint.sh && \
    chown -R appuser:appuser /app

# Переключаемся на непривилегированного пользователя
USER appuser

# Экспонируем порт приложения
EXPOSE 8000

# Используем entrypoint для инициализации (миграции + запуск)
ENTRYPOINT ["/entrypoint.sh"]

# Команда по умолчанию для запуска приложения
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
