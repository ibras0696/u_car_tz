# Сервис инцидентов

Небольшое FastAPI-приложение для фиксации и управления инцидентами с идемпотентными запросами. Данные хранятся в Postgres, миграции — Alembic.

## Стек
- Python 3.11, FastAPI, SQLAlchemy.
- Postgres 15 (по умолчанию) / SQLite для локального теста.
- Alembic для миграций.
- Pytest + coverage, Ruff, Black.
- Docker / Docker Compose, Makefile.

## Быстрый старт (локально)
1. Установить зависимости: `make install` (или `pip install -r requirements-dev.txt`).
2. Применить миграции: `make migrate` (использует `DATABASE_URL`, по умолчанию Postgres из compose).
3. Запустить API: `make run`.
4. Открыть Swagger: `http://localhost:8000/docs`.

## Быстрый старт (Docker)
1. Скопировать env: `cp .env.example .env`.
2. Поднять сервисы: `make up` (API + Postgres). Логи: `make logs`. Перезапуск: `make restart`.
3. Остановить: `make down` или `make downv` (с удалением томов).

## Эндпоинты
- `POST /incidents` — создать инцидент. Заголовок `Idempotency-Key: <uuid>` позволяет безопасно повторять запрос.
- `GET /incidents?status=in_progress` — список инцидентов, фильтр по статусу.
- `PATCH /incidents/{id}/status` — обновить статус (`new`, `in_progress`, `resolved`, `closed`), поддерживает `Idempotency-Key`.

Пример создания:
```bash
curl -X POST http://localhost:8000/incidents \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: create-001" \
  -d '{"description": "Самокат офлайн", "source": "operator"}'
```

Пример обновления статуса:
```bash
curl -X PATCH http://localhost:8000/incidents/1/status \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: update-001" \
  -d '{"status": "resolved"}'
```

## Схемы
- Общая схема API ↔ DB:  
  ![Схема сервисов](docs/images/image-4.png)
- Дополнительная схема (обмен/статусы):  
  ![Схема 2](docs/images/image-5.png)

## Swagger (скриншоты)
![Swagger 1](docs/images/image.png)  
![Swagger 2](docs/images/image-1.png)  
![Swagger 3](docs/images/image-2.png)  
![Swagger 4](docs/images/image-3.png)

## Инструменты
- Тесты: `make test` (coverage.xml).
- Миграции: `make migrate` локально; в Docker миграции запускаются автоматически (`docker-entrypoint.sh`).
- Линт/форматирование: `make lint`, `make fmt`.

## Примечания
- Идемпотентные ключи хранятся в таблице `idempotency_keys` с хешем тела запроса и TTL очисткой.
- APP_ENV управляет автосозданием таблиц (в проде только миграции).
- Для быстрого локального запуска можно указать `DATABASE_URL=sqlite:///./incidents.db` перед `make run`.
