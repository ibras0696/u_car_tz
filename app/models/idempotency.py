"""
Таблица для отслеживания идемпотентных ключей и предотвращения повторной обработки.
Храним хеш запроса, чтобы обнаруживать несовпадающие повторы.
"""

from sqlalchemy import Column, DateTime, Index, Integer, String, UniqueConstraint, func

from app.db.session import Base


class IdempotencyKey(Base):
    """
    Запись об идемпотентности для входящих запросов.

    Атрибуты
    --------
    id : int
        Первичный ключ.
    key : str
        Уникальный ключ, который прислал клиент.
    request_hash : str
        Детеминированный хеш тела запроса для проверки совпадений.
    resource_id : int
        Идентификатор инцидента, созданного или обновленного запросом.
    operation : str
        Название операции, например `create_incident` или `update_status`.
    status_code : int
        HTTP-статус, возвращенный при первой обработке.
    created_at : datetime
        Время сохранения ключа.
    """

    __tablename__ = "idempotency_keys"
    __table_args__ = (
        UniqueConstraint("key", name="uq_idempotency_key"),
        Index("ix_idempotency_key_key", "key", unique=True),
        Index("ix_idempotency_key_created_at", "created_at"),
    )

    id = Column(Integer, primary_key=True)
    key = Column(String(length=100), nullable=False)
    request_hash = Column(String(length=128), nullable=False)
    resource_id = Column(Integer, nullable=False)
    operation = Column(String(length=50), nullable=False)
    status_code = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
