from decimal import Decimal
from typing import List

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Numeric, Enum, Integer

from db.base import BaseModel
from enums.payment import OrderPaymentStatus


class Order(BaseModel):
    """
    Модель заказа.
    Хранит информацию о сумме заказа и текущем статусе оплаты.
    """

    __tablename__ = "orders"

    amount_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), comment="Полная стоимость заказа.")
    amount_paid: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=0,
        comment="Сумма всех успешных платежей."
    )
    payment_status: Mapped[OrderPaymentStatus] = mapped_column(
        Enum(OrderPaymentStatus),
        default=OrderPaymentStatus.UNPAID,
        comment="Статус оплаты заказа."
    )
    version: Mapped[int] = mapped_column(Integer, default=1, comment="Версия записи для optimistic locking.")
    payments: Mapped[List["Payment"]] = relationship(back_populates="order")
