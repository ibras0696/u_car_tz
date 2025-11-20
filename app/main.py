"""
Точка входа FastAPI-приложения: подключаем роуты и создаем таблицы при запуске.
"""

from fastapi import FastAPI

from app.api.routes import router as incidents_router
from app.core.config import get_settings
from app.db.session import Base, engine

settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Простой API для записи и управления инцидентами с идемпотентными запросами.",
)


@app.on_event("startup")
def startup_event() -> None:
    """
    Создает таблицы при старте только в локальной среде.
    В проде должна использоваться миграция Alembic.

    :return: None
    """

    if settings.app_env.lower() in {"local", "dev"}:
        Base.metadata.create_all(bind=engine)


app.include_router(incidents_router)
