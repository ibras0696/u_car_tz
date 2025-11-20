#!/usr/bin/env sh
set -e

echo ">> Применяю миграции Alembic"
alembic upgrade head

echo ">> Запускаю приложение"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
