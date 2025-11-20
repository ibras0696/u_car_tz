# Сервис инцидентов

Небольшой сервис на FastAPI для фиксации и управления инцидентами с идемпотентными запросами.

## Быстрый старт (локально)
1. Установить зависимости и виртуальное окружение: `make install` (или `pip install -r requirements-dev.txt` в любимом venv)
2. Запустить API (использует `DATABASE_URL`, по умолчанию Postgres из docker-compose): `make run`
3. Открыть документацию: `http://localhost:8000/docs`

## Быстрый старт (Docker)
1. Скопировать переменные: `cp .env.example .env`
2. Поднять сервисы: `make docker-up`
3. Остановить: `make docker-down`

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
- Линт: `make lint`
- Форматирование: `make fmt`

## Примечания
- Ключи идемпотентности хранятся в БД вместе с хешем запроса, чтобы выявлять конфликтные повторы.
- По умолчанию используется Postgres (`docker-compose.yml`). Для быстрых локальных проверок можно выставить `DATABASE_URL=sqlite:///./incidents.db` перед `make run`.
