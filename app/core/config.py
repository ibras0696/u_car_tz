"""
Настройки приложения: читаем переменные окружения и задаем удобные значения по умолчанию.
Это позволяет локально работать без доп. конфигов и оставаться гибкими в Docker.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Хранилище настроек сервиса.

    Параметры
    ---------
    database_url : str
        Строка подключения к базе в формате SQLAlchemy.
    app_name : str
        Человекочитаемое имя для OpenAPI и логов.
    """

    database_url: str = Field(default="postgresql://postgres:postgres@db:5432/incidents")
    app_name: str = Field(default="Incident Service")
    app_env: str = Field(default="local", description="Среда: local|dev|prod")

    class Config:
        """Настройка Pydantic: читаем переменные окружения без учета регистра."""

        env_prefix = ""
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    """
    Собирает и кэширует настройки, чтобы не читать окружение на каждый запрос.

    Возвращает
    ----------
    Settings
        Заполненный экземпляр настроек.
    """

    return Settings()
