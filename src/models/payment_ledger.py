from decimal import Decimal

from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import ForeignKey, Numeric, String

from config import ModelIDType
from db.base import BaseModel


class PaymentLedger(BaseModel):
    """
    Ledger таблица операций по платежам.
    Используется для хранения всех финансовых операций:
    deposit / refund.
    """

    __tablename__ = "payment_ledger"

    payment_id: Mapped[ModelIDType] = mapped_column(ForeignKey("payments.id"), comment="ID платежа.")
    operation: Mapped[str] = mapped_column(String, comment="Тип операции (deposit / refund).")
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), comment="Сумма операции.")
