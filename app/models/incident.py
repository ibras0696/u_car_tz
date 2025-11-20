"""
SQLAlchemy-модель инцидента для сохранения в базе.
Модели вынесены отдельно от Pydantic-схем для явного разделения слоев.
"""

from enum import Enum

from sqlalchemy import Column, DateTime, Integer, String, func
from sqlalchemy import Enum as PgEnum

from app.db.session import Base


class IncidentStatus(str, Enum):
    """Допустимые статусы жизненного цикла инцидента."""

    NEW = "new"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class IncidentSource(str, Enum):
    """Источник сообщения об инциденте для контекста."""

    OPERATOR = "operator"
    MONITORING = "monitoring"
    PARTNER = "partner"
    OTHER = "other"


class Incident(Base):
    """
    Инцидент, который хранится в реляционной базе.

    Атрибуты
    --------
    id : int
        Первичный ключ.
    description : str
        Человекочитаемое описание проблемы.
    status : IncidentStatus
        Текущий статус инцидента.
    source : IncidentSource
        Откуда пришла заявка.
    created_at : datetime
        Время создания записи.
    """

    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(String(length=500), nullable=False)
    status = Column(PgEnum(IncidentStatus), nullable=False, default=IncidentStatus.NEW, index=True)
    source = Column(PgEnum(IncidentSource), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
