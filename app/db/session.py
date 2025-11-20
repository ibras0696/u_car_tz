"""
Работа с базой данных: создаем движок SQLAlchemy и фабрику сессий.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# Движок создается один раз на процесс; пул позволяет переиспользовать соединения.
engine = create_engine(settings.database_url, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Отдает сессию БД как зависимость FastAPI.

    Возвращает
    ----------
    Generator[Session, None, None]
        Активную сессию, которая закрывается после обработки запроса.
    """

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
