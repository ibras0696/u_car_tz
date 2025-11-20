# Сервис инцидентов

Небольшой сервис на FastAPI для фиксации и управления инцидентами с идемпотентными запросами.

## Быстрый старт (локально)
1. Установить зависимости и виртуальное окружение: `make install` (или `pip install -r requirements-dev.txt` в любимом venv)
2. Применить миграции (локально): `make migrate` (использует `DATABASE_URL`, по умолчанию Postgres из docker-compose)
3. Запустить API: `make run`
4. Открыть документацию: `http://localhost:8000/docs`

## Быстрый старт (Docker)
1. Скопировать переменные: `cp .env.example .env`
2. Поднять сервисы: `make up` (поднимет API и Postgres). Логи: `make logs`. Перезапуск с пересборкой: `make restart`.
3. Остановить: `make down` или `make downv` (с удалением томов)

## Эндпоинты
- `POST /incidents` — создать инцидент. Заголовок `Idempotency-Key: <uuid>` делает запрос безопасным для повторов.
- `GET /incidents?status=in_progress` — список инцидентов с фильтром по статусу.
- `PATCH /incidents/{id}/status` — обновить статус (enum: `new`, `in_progress`, `resolved`, `closed`). Также поддерживает `Idempotency-Key`.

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

## Инструменты
- Тесты и покрытие: `make test` (генерирует coverage.xml, сейчас >80%).
- Миграции: `make migrate` локально; в Docker миграции применяются автоматически через entrypoint.
- Линт: `make lint`
- Форматирование: `make fmt`

## Примечания
- Ключи идемпотентности хранятся в БД вместе с хешем запроса, чтобы выявлять конфликтные повторы.
- В контейнере миграции Alembic запускаются автоматически перед стартом серверa (`docker-entrypoint.sh`).
- По умолчанию используется Postgres (`docker-compose.yml`). Для быстрых локальных проверок можно выставить `DATABASE_URL=sqlite:///./incidents.db` перед `make run`.
