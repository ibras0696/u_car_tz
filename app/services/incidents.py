"""
Сервисный слой: бизнес-логика инцидентов и обработка идемпотентности.
Здесь нет привязки к FastAPI, поэтому функции легко тестировать.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import IdempotencyKey, Incident, IncidentSource, IncidentStatus

# Сколько времени храним идемпотентные ключи (часы).
IDEMPOTENCY_TTL_HOURS = 24 * 7


def _hash_payload(payload: dict) -> str:
    """
    Создает детерминированный хеш тела запроса для сравнения повторов.

    Параметры
    ---------
    payload : dict
        Тело запроса, которое нужно сравнить при повторе.

    Возвращает
    ----------
    str
        Hex-хеш нормализованного тела.
    """

    normalized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _find_existing_key(db: Session, key: str) -> IdempotencyKey | None:
    """
    Ищет ранее сохраненный идемпотентный ключ.

    Параметры
    ---------
    db : Session
        Активная сессия SQLAlchemy.
    key : str
        Ключ идемпотентности от клиента.

    Возвращает
    ----------
    IdempotencyKey | None
        Найденную запись или None, если ключ не использовался.
    """

    return db.execute(select(IdempotencyKey).where(IdempotencyKey.key == key)).scalar_one_or_none()


def _store_idempotency_key(  # noqa: PLR0913
    db: Session,
    *,
    key: str,
    payload_hash: str,
    resource_id: int,
    operation: str,
    status_code: int,
) -> None:
    """
    Сохраняет обработанный идемпотентный ключ, чтобы не повторять работу.

    Параметры
    ---------
    db : Session
        Активная сессия SQLAlchemy.
    key : str
        Ключ от клиента.
    payload_hash : str
        Хеш тела запроса для проверки совпадений.
    resource_id : int
        ID инцидента, созданного или обновленного запросом.
    operation : str
        Название операции.
    status_code : int
        HTTP-статус, возвращенный при первой обработке.
    """

    record = IdempotencyKey(
        key=key,
        request_hash=payload_hash,
        resource_id=resource_id,
        operation=operation,
        status_code=status_code,
    )
    db.add(record)
    db.commit()


def _cleanup_expired_keys(db: Session) -> None:
    """
    Удаляет устаревшие идемпотентные ключи старше TTL.
    Это простой синоним cron-задачи, чтобы не плодить записи.
    """

    cutoff = datetime.now(timezone.utc) - timedelta(hours=IDEMPOTENCY_TTL_HOURS)  # noqa: UP017
    stmt = delete(IdempotencyKey).where(IdempotencyKey.created_at < cutoff)
    db.execute(stmt)
    db.commit()


def _validate_or_get_cached(
    db: Session, *, key: str | None, payload: dict, operation: str
) -> IdempotencyKey | None:
    """
    Проверяет тело запроса на совпадение с прошлой обработкой ключа.

    Параметры
    ---------
    db : Session
        Активная сессия SQLAlchemy.
    key : str | None
        Ключ идемпотентности. Если нет, проверка пропускается.
    payload : dict
        Тело запроса, которое должно совпасть.
    operation : str
        Название операции, чтобы не переиспользовать ключ для другого действия.

    Возвращает
    ----------
    IdempotencyKey | None
        Уже обработанный ключ, если тело совпало; иначе None.

    Исключения
    ----------
    HTTPException
        Если ключ переиспользован с другим телом или операцией.
    """

    if not key:
        return None

    payload_hash = _hash_payload(payload)
    existing = _find_existing_key(db, key)
    if not existing:
        return None

    if existing.request_hash != payload_hash or existing.operation != operation:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency key was reused with a different payload or operation.",
        )
    return existing


def create_incident(
    db: Session, *, description: str, source: IncidentSource, idempotency_key: str | None = None
) -> tuple[Incident, int]:
    """
    Создает новый инцидент, если это не повтор идемпотентного вызова.

    Параметры
    ---------
    db : Session
        Активная сессия SQLAlchemy.
    description : str
        Человекочитаемое описание инцидента.
    source : str
        Источник (operator, monitoring, partner, other).
    idempotency_key : str | None
        Если передан, запрос становится идемпотентным и вернет старый результат.

    Возвращает
    ----------
    tuple[Incident, int]
        Инцидент и HTTP-статус (201 при создании или 201/200 при повторе).
    """

    payload = {"description": description, "source": source.value}
    cached = _validate_or_get_cached(
        db, key=idempotency_key, payload=payload, operation="create_incident"
    )
    if cached:
        incident = db.get(Incident, cached.resource_id)
        if not incident:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cached idempotent result is missing. Please retry with a new key.",
            )
        return incident, status.HTTP_200_OK

    incident = Incident(description=description, source=source, status=IncidentStatus.NEW)
    db.add(incident)
    db.commit()
    db.refresh(incident)

    if idempotency_key:
        _cleanup_expired_keys(db)
        payload_hash = _hash_payload(payload)
        _store_idempotency_key(
            db,
            key=idempotency_key,
            payload_hash=payload_hash,
            resource_id=incident.id,
            operation="create_incident",
            status_code=status.HTTP_201_CREATED,
        )

    return incident, status.HTTP_201_CREATED


def list_incidents(db: Session, *, status_filter: IncidentStatus | None = None) -> list[Incident]:
    """
    Возвращает инциденты с опциональным фильтром по статусу.

    Параметры
    ---------
    db : Session
        Активная сессия SQLAlchemy.
    status_filter : str | None
        Если задан, возвращаются только инциденты с этим статусом.

    Возвращает
    ----------
    list[Incident]
        Набор инцидентов, подходящих под фильтр.
    """

    query = select(Incident)
    if status_filter:
        query = query.where(Incident.status == status_filter)
    result = db.execute(query).scalars().all()
    return result


def update_incident_status(
    db: Session,
    *,
    incident_id: int,
    new_status: IncidentStatus,
    idempotency_key: str | None = None,
) -> tuple[Incident, int]:
    """
    Обновляет статус инцидента, поддерживая идемпотентность при наличии ключа.

    Параметры
    ---------
    db : Session
        Активная сессия SQLAlchemy.
    incident_id : int
        ID инцидента для обновления.
    new_status : str
        Значение из IncidentStatus.
    idempotency_key : str | None
        Если передан, повторные вызовы с тем же ключом безопасны.

    Возвращает
    ----------
    Incident
        Обновленный инцидент.

    Исключения
    ----------
    HTTPException
        Если инцидент не найден или тело повтора отличается.
    """

    payload = {"incident_id": incident_id, "status": new_status.value}
    cached = _validate_or_get_cached(
        db, key=idempotency_key, payload=payload, operation="update_status"
    )
    if cached:
        incident = db.get(Incident, cached.resource_id)
        if not incident:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cached idempotent update cannot be replayed because the incident is missing.",
            )
        return incident, status.HTTP_200_OK

    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    incident.status = new_status
    db.commit()
    db.refresh(incident)

    if idempotency_key:
        _cleanup_expired_keys(db)
        payload_hash = _hash_payload(payload)
        _store_idempotency_key(
            db,
            key=idempotency_key,
            payload_hash=payload_hash,
            resource_id=incident.id,
            operation="update_status",
            status_code=status.HTTP_200_OK,
        )

    return incident, status.HTTP_200_OK
