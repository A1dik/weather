#!/bin/bash
set -e

echo "Starting Weather Service initialization..."

# Ожидание готовности PostgreSQL
echo "Waiting for PostgreSQL to be ready..."
until python -c "
import asyncio
import asyncpg
import sys
import os

async def check_db():
    try:
        conn = await asyncpg.connect(os.getenv('DATABASE_URL').replace('+asyncpg', ''))
        await conn.close()
        return True
    except Exception:
        return False

result = asyncio.run(check_db())
sys.exit(0 if result else 1)
" 2>/dev/null; do
    echo "PostgreSQL is unavailable - waiting..."
    sleep 2
done

echo "PostgreSQL is ready!"

# Применение миграций Alembic
echo "Applying database migrations..."
alembic upgrade head

if [ $? -eq 0 ]; then
    echo "Migrations applied successfully!"
else
    echo "Migration failed!"
    exit 1
fi

echo "Initialization completed. Starting application..."

# Запуск основной команды контейнера
exec "$@"
