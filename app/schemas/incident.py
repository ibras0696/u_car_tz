"""
Pydantic-схемы для входящих запросов и исходящих ответов по инцидентам.
Схемы делают контракт API явным и валидируемым.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.models.incident import IncidentSource, IncidentStatus


class IncidentBase(BaseModel):
    """
    Общие поля, которые используются в запросах/ответах по инцидентам.

    Атрибуты
    --------
    description : str
        Короткое человекочитаемое описание проблемы.
    source : IncidentSource
        Откуда пришел инцидент.
    """

    description: str = Field(
        ...,
        description="Human readable description of the incident.",
        min_length=1,
        max_length=500,
    )
    source: IncidentSource = Field(
        ..., description="Source of the incident report, e.g., operator or monitoring."
    )


class IncidentCreate(IncidentBase):
    """
    Тело запроса для создания инцидента. Статус по умолчанию — NEW.
    """


class IncidentResponse(IncidentBase):
    """
    Схема ответа клиенту, включает сгенерированные идентификаторы.

    Атрибуты
    --------
    id : int
        Идентификатор инцидента в базе.
    status : IncidentStatus
        Текущий статус инцидента.
    created_at : datetime
        Время, когда инцидент был записан.
    """

    id: int
    status: IncidentStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class IncidentStatusUpdate(BaseModel):
    """
    Тело запроса для обновления только статуса инцидента.
    """

    status: IncidentStatus = Field(
        ..., description="New status value such as in_progress or resolved."
    )


class IncidentsListFilters(BaseModel):
    """
    Схема query-параметров для фильтрации списка по статусу.
    """

    status: IncidentStatus | None = Field(
        default=None, description="If passed, filter incidents by this status."
    )
