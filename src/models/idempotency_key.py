from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import JSON

from db.base import BaseIdempotencyKeyModel


class IdempotencyKey(BaseIdempotencyKeyModel):
    """
    Таблица idempotency ключей.
    Позволяет избежать повторного выполнения одной и той же операции.
    """

    __tablename__ = "idempotency_keys"

    response_body: Mapped[dict] = mapped_column(JSON, comment="Сохраненный ответ API.")
