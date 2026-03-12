from enum import Enum as BaseEnum


class PaymentType(str, BaseEnum):
    """Тип платежа."""

    CASH = "cash"
    ACQUIRING = "acquiring"


class PaymentStatus(str, BaseEnum):
    """Статус платежа."""

    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    REFUNDED = "refunded"


class OrderPaymentStatus(str, BaseEnum):
    """Статус оплаты заказа."""

    UNPAID = "unpaid"
    PARTIAL = "partial"
    PAID = "paid"
