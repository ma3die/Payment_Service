from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import ForeignKey, Enum, Numeric, String

from config import ModelIDType
from db.base import BaseModel
from enums.payment import PaymentType, PaymentStatus


class Payment(BaseModel):
    """ Модель платежа. Один заказ может иметь несколько платежей."""

    __tablename__ = "payments"

    order_id: Mapped[ModelIDType] = mapped_column(
        ForeignKey("orders.id"),
        comment="ID заказа, к которому относится платеж."
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), comment="Сумма платежа.")
    type: Mapped[PaymentType] = mapped_column(Enum(PaymentType), comment="Тип платежа.")
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus),
        default=PaymentStatus.PENDING,
        comment="Текущий статус платежа."
    )
    bank_payment_id: Mapped[Optional[str]] = mapped_column(
        String,
        nullable=True,
        comment="ID платежа на стороне банка (если используется эквайринг)."
    )
    refunded_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=0,
        comment="Остаток возврата"
    )
    order: Mapped["Order"] = relationship(back_populates="payments")
