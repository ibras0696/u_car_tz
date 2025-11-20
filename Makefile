PYTHON := python3
VENV := .venv
BASE_URL ?= http://localhost:8000

.PHONY: install fmt lint test migrate run build up down downv restart logs curl-demo clean

install:
	@echo ">> Создаю виртуальное окружение и ставлю зависимости"
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -e '.[dev]'

fmt:
	@echo ">> Форматирование кода (black)"
	$(VENV)/bin/black app tests

lint:
	@echo ">> Линт (ruff) и проверка форматирования (black --check)"
	$(VENV)/bin/ruff check app tests
	$(VENV)/bin/black --check app tests

test:
	@echo ">> Запуск тестов с покрытием"
	PYTHONPATH=. $(VENV)/bin/pytest

migrate:
	@echo ">> Применяю миграции Alembic"
	APP_ENV=local PYTHONPATH=. $(VENV)/bin/alembic upgrade head

run:
	@echo ">> Локальный запуск uvicorn с hot-reload"
	PYTHONPATH=. $(VENV)/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

build:
	@echo ">> Сборка Docker-образа ucar-incidents:latest"
	docker build -t ucar-incidents:latest .

up:
	@echo ">> Поднимаю Docker Compose (API + Postgres)"
	docker-compose up -d --build

down:
	@echo ">> Останавливаю Docker Compose"
	docker-compose down 

downv:
	@echo ">> Останавливаю Docker Compose и удаляю данные томов"
	docker-compose down -v

restart:
	@echo ">> Перезапускаю Docker Compose (down -> up)"
	docker-compose down -v
	docker-compose up -d --build

logs:
	@echo ">> Логи Docker Compose"
	docker-compose logs -f

curl-demo:
	@echo ">> Демонстрация API через curl"
	curl -s -X POST $(BASE_URL)/incidents \
	  -H "Content-Type: application/json" \
	  -H "Idempotency-Key: demo-create" \
	  -d '{"description": "Demo incident", "source": "operator"}' | jq .
	curl -s $(BASE_URL)/incidents | jq .
	curl -s -X PATCH $(BASE_URL)/incidents/1/status \
	  -H "Content-Type: application/json" \
	  -H "Idempotency-Key: demo-update" \
	  -d '{"status": "resolved"}' | jq .

clean:
	@echo ">> Чищу окружение и временные файлы"
	rm -rf $(VENV) .pytest_cache .coverage coverage.xml __pycache__ */__pycache__
