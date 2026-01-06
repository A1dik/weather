# Weather Service API

Асинхронный REST микросервис для сбора и управления данными о погоде. Сервис получает актуальные данные о погоде из публичного источника (Open-Meteo), сохраняет их в PostgreSQL, периодически обновляет и предоставляет CRUD операции через RESTful API.

## Описание архитектуры

### Технологический стек

- **Backend**: Python 3.11+, FastAPI, Pydantic
- **База данных**: PostgreSQL 16
- **ORM**: SQLAlchemy (async) + Alembic (миграции)
- **HTTP клиент**: httpx (асинхронный)
- **Планировщик**: APScheduler (AsyncIOScheduler)
- **Тестирование**: pytest, pytest-asyncio
- **Контейнеризация**: Docker, Docker Compose

### Паттерны и принципы

**Асинхронность**: Все слои полностью асинхронны (API, БД, HTTP, scheduler)

**Внедрена отказоустойчивость**:
- Ретраи с exponential backoff для внешнего API
- Circuit Breaker для быстрого отказа при падении провайдера
- Таймауты на все external операции
- Advisory lock для предотвращения параллельных обновлений в multi-instance окружении

**Идемпотентность**: Обновления используют upsert паттерн (INSERT ... ON CONFLICT UPDATE)

**Разделение ответственности**:
- API роуты: валидация входа, вызов сервиса, возврат ответа
- Сервисы: бизнес-логика, оркестрация
- Провайдер: коммуникация с внешним API
- DAO: работа с БД

**Структурное логирование**: JSON логи в stdout с request_id, duration_ms, контекстом

## Модели которые есть

### locations
Список отслеживаемых локаций (источник для периодического обновления)

- `id` (UUID, primary key)
- `city` (string)
- `country` (string)
- `latitude` (float, -90 до 90)
- `longitude` (float, -180 до 180)
- `timezone` (string, опционально)
- `is_active` (bool)
- `created_at`, `updated_at` (timestamps)

Уникальность: `UNIQUE(city, country)`

### weather_observations
Последнее известное состояние погоды по локации (один-к-одному с location)

- `id` (UUID, primary key)
- `location_id` (FK - locations, unique)
- `temperature_c` (float)
- `humidity_percent` (float)
- `pressure_hpa` (float)
- `wind_speed_mps` (float)
- `source` (string)
- `observed_at` (timestamp, время от провайдера)
- `fetched_at` (timestamp, когда запросили)
- `created_at`, `updated_at` (timestamps)

Индексы: `location_id`, `fetched_at`

### audit_logs
Логирование всех действий с возможностью фильтрации.

- `id` (UUID, primary key)
- `ts` (timestamp)
- `level` (INFO/WARN/ERROR)
- `action` (CREATE/UPDATE/DELETE/FETCH/REFRESH/SCHEDULER_RUN)
- `entity` (location/weather)
- `entity_id` (UUID, опционально)
- `message` (text)
- `meta` (JSON, контекст: ip, duration_ms, diff и т.п.)

Индексы: `ts`, `action`, `entity`, `level`

## Быстрый старт

### Требования

- Docker и Docker Compose
- Python 3.11+ 
- PostgreSQL 16+ (если запуск без докера)

### Установка и запуск

#### Вариант 1: Docker Compose 

```bash
# Клонирование репозитория
git clone <repo-url>
cd weather-service

# Копирование шаблона переменных окружения
cp .env.example .env

# Запуск сервиса (сборка образов + миграции + старт)
docker-compose up --build

# API доступна на http://localhost:8000
# Swagger UI: http://localhost:8000/docs
# ReDoc: http://localhost:8000/redoc
```

#### Вариант 2: Локальная разработка

```bash
# Установка зависимостей
pip install -r requirements-dev.txt

# Копирование конфига
cp .env.example .env

# Запуск только БД в Docker
docker-compose up -d db

# Ожидание готовности БД (проверка health check)
sleep 10

# Применение миграций
alembic upgrade head

# Запуск приложения
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Добавление локации

После запуска сервиса можно добавить локацию через API:

```bash
curl -X POST http://localhost:8000/locations \
  -H "Content-Type: application/json" \
  -d '{
    "city": "Almaty",
    "country": "Kazakhstan",
    "latitude": 55.7558,
    "longitude": 37.6173
  }'
```

Или через Swagger UI: http://localhost:8000/docs

### Периодическое обновление

Scheduler автоматически запускается при старте приложения и обновляет погоду для всех активных локаций каждые 300 секунд (можете настроить через `WEATHER_UPDATE_INTERVAL_SECONDS`)

можете обновить конкретную локацию:

```bash
curl -X POST http://localhost:8000/weather/refresh/{location_id}
```

## Конфигурация

Все параметры конфигурируются через переменные окружения (`.env` файл)

```bash
# Обязательные
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/weather
WEATHER_PROVIDER_BASE_URL=https://api.open-meteo.com/v1

# API и обновления
WEATHER_UPDATE_INTERVAL_SECONDS=300          # Интервал обновления погоды (сек)
HTTP_TIMEOUT_SECONDS=5                       # Таймаут HTTP запросов (сек)
HTTP_RETRIES=3                               # Максимум попыток ретрая
LOG_LEVEL=INFO                               # Уровень логирования

# Circuit Breaker
CB_FAILURE_THRESHOLD=5                       # Количество ошибок для открытия брейкера
CB_RESET_TIMEOUT_SECONDS=30                  # Время для перехода в HALF_OPEN (сек)

# Concurrency
MAX_CONCURRENT_REQUESTS=10                   # Лимит параллельных запросов к провайдеру

# Безопасность 
API_KEY=your-secret-key                      # Ключ для write операций
```

## API Endpoints

### Health Checks

- `GET /health` - базовая проверка статуса
- `GET /ready` - проверка подключения к БД

### Locations (управление локациями)

- `POST /locations` - создать локацию
- `GET /locations?page=1&page_size=10&is_active=true` - список с пагинацией
- `GET /locations/{id}` - получить локацию
- `PATCH /locations/{id}` - обновить локацию
- `DELETE /locations/{id}` - удалить локацию

### Weather (данные о погоде)

- `GET /weather?page=1&page_size=10` - список последних наблюдений
- `GET /weather/{location_id}` - последние данные по локации
- `POST /weather/refresh/{location_id}` - принудительное обновление из провайдера
- `PATCH /weather/{location_id}` - ручное изменение данных

### Audit Logs (логирование)

- `GET /logs?action=CREATE&entity=location&level=INFO&page=1` - список логов с фильтрацией
- `GET /logs/{id}` - получить логу

## Тестирование

### Unit тесты

```bash
# Запуск всех unit тестов
pytest tests/unit/

# Circuit Breaker
pytest tests/unit/test_circuit_breaker.py -v

# Weather Provider (парсинг API)
pytest tests/unit/test_weather_provider.py -v
```

### API тесты (интеграционные)

```bash
# Запуск всех API тестов
pytest tests/api/ -v

# Отдельный файл
pytest tests/api/test_locations.py -v
```


### Масштабирование

- HTTP клиент переиспользует соединение
- Асинхронная БД поддерживает пул соединений
- Scheduler с Semaphore ограничивает параллельные запросы к провайдеру
- Структурное логирование позволяет анализировать производительность

### Безопасность

- Все входные данные валидируются через Pydantic
- Опциональная защита write операций через X-API-Key заголовок
- Таймауты предотвращают зависшие соединения
- Secrets хранятся в переменных окружения, не в коде

Смотрите CLAUDE.md для технических деталей архитектуры и рекомендаций по разработке.
