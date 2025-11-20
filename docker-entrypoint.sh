#!/usr/bin/env sh
set -e

# Ожидаем готовности базы перед миграцией
echo ">> Жду готовности базы данных $DATABASE_URL"
python - <<'PY'
import os
import time
import sys
import psycopg2
from urllib.parse import urlparse

url = os.environ.get("DATABASE_URL")
parsed = urlparse(url)

conn_params = {
    "dbname": parsed.path.lstrip("/"),
    "user": parsed.username,
    "password": parsed.password,
    "host": parsed.hostname,
    "port": parsed.port or 5432,
}

for _ in range(30):
    try:
        psycopg2.connect(**conn_params).close()
        print(">> БД доступна")
        sys.exit(0)
    except Exception as exc:
        print(f">> БД не готова, жду... ({exc})")
        time.sleep(2)

print(">> Не удалось дождаться БД", file=sys.stderr)
sys.exit(1)
PY

echo ">> Применяю миграции Alembic"
alembic upgrade head

echo ">> Запускаю приложение"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
