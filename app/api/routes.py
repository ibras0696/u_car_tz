"""
HTTP-маршруты для операций с инцидентами.
Держим роуты отдельно, чтобы точка входа приложения была лаконичной.
"""

from fastapi import APIRouter, Depends, Header, Response, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.incident import (
    IncidentCreate,
    IncidentResponse,
    IncidentsListFilters,
    IncidentStatusUpdate,
)
from app.services.incidents import create_incident, list_incidents, update_incident_status

router = APIRouter()


@router.post(
    "/incidents",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать новый инцидент",
)
def create_incident_endpoint(
    payload: IncidentCreate,
    response: Response,
    db: Session = Depends(get_db),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> IncidentResponse:
    """
    Создает новый инцидент.

    :param payload: Тело запроса с описанием и источником.
    :param response: Объект ответа для выставления корректного кода при повторе.
    :param db: Сессия базы из зависимости.
    :param idempotency_key: Необязательный заголовок для безопасных повторов.
    :return: Созданный инцидент или найденный по идемпотентному ключу.
    """

    incident, status_code = create_incident(
        db,
        description=payload.description,
        source=payload.source,
        idempotency_key=idempotency_key,
    )
    # FastAPI использует статус из декоратора, здесь выставляем нужный при повторе.
    if response is not None:
        response.status_code = status_code
    return incident


@router.get(
    "/incidents",
    response_model=list[IncidentResponse],
    summary="Список инцидентов с необязательным фильтром по статусу",
)
def list_incidents_endpoint(
    filters: IncidentsListFilters = Depends(),
    db: Session = Depends(get_db),
) -> list[IncidentResponse]:
    """
    Возвращает инциденты для списка, с фильтром по статусу.

    :param filters: Параметры запроса с опциональным статусом.
    :param db: Сессия базы из зависимости.
    :return: Список инцидентов, удовлетворяющих фильтру.
    """

    return list_incidents(db, status_filter=filters.status)


@router.patch(
    "/incidents/{incident_id}/status",
    response_model=IncidentResponse,
    summary="Обновить статус инцидента по идентификатору",
)
def update_incident_status_endpoint(
    incident_id: int,
    payload: IncidentStatusUpdate,
    response: Response,
    db: Session = Depends(get_db),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> IncidentResponse:
    """
    Меняет статус выбранного инцидента.

    :param incident_id: Идентификатор инцидента для обновления.
    :param payload: Новое значение статуса.
    :param response: Объект ответа для выставления корректного кода.
    :param db: Сессия базы из зависимости.
    :param idempotency_key: Необязательный ключ для безопасных повторов.
    :return: Обновленный инцидент.
    """

    incident, status_code = update_incident_status(
        db,
        incident_id=incident_id,
        new_status=payload.status,
        idempotency_key=idempotency_key,
    )
    response.status_code = status_code
    return incident
