from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config import ModelIDType
from models.order import Order
from models.payment import Payment
from models.payment_ledger import PaymentLedger
from models.idempotency_key import IdempotencyKey

from enums.payment import PaymentStatus, PaymentType, OrderPaymentStatus
from services.bank_client import BankClient
from core.exceptions import (
    OrderNotFound,
    PaymentNotFound,
    PaymentAmountExceeded,
    InvalidPaymentState
)


class PaymentService:
    """Основной сервис управления платежами."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.bank = BankClient()

    async def create_payment(
            self,
            order_id: ModelIDType,
            amount: Decimal,
            payment_type: PaymentType,
            idempotency_key: str | None = None

    ) -> Payment:
        """Создает платеж."""

        if idempotency_key:
            stmt = select(IdempotencyKey).where(IdempotencyKey.key == idempotency_key)
            existing = await self.db.execute(stmt)
            existing_key = existing.scalar_one_or_none()
            if existing_key:
                return Payment(**existing_key.response_body)

        result = await self.db.execute(
            select(Order).where(Order.id == order_id).with_for_update()
        )

        order: Order | None = result.scalar_one_or_none()

        if not order:
            raise OrderNotFound()

        if order.amount_paid + amount > order.amount_total:
            raise PaymentAmountExceeded()

        payment = Payment(
            order_id=order_id,
            amount=amount,
            type=payment_type,
        )

        self.db.add(payment)
        await self.db.flush()

        if payment_type == PaymentType.CASH:
            payment.status = PaymentStatus.SUCCESS
            order.amount_paid += amount

        else:
            bank_id: str = await self.bank.start_payment(order_id, amount)
            payment.bank_payment_id = bank_id
            payment.status = PaymentStatus.PENDING

        ledger = PaymentLedger(
            payment_id=payment.id,
            operation="deposit",
            amount=amount,
        )
        self.db.add(ledger)

        await self._update_order_status(order)

        if idempotency_key:
            self.db.add(
                IdempotencyKey(
                    key=idempotency_key,
                    response_body=payment.to_dict(),
                )
            )

        await self.db.commit()
        return payment

    async def refund_payment(self, payment_id: ModelIDType, amount: Decimal | None = None, ) -> Payment:
        """Возвращает платеж."""
        payment: Payment | None = await self.db.get(Payment, payment_id)

        if not payment:
            raise PaymentNotFound()
        if payment.status != PaymentStatus.SUCCESS:
            raise InvalidPaymentState()

        refund_amount = amount or (payment.amount - payment.refunded_amount)
        if refund_amount <= 0:
            raise InvalidPaymentState("Refund amount must be positive")
        if payment.refunded_amount + refund_amount > payment.amount:
            raise PaymentAmountExceeded("Refund amount exceeds payment remaining")

        result = await self.db.execute(
            select(Order).where(Order.id == payment.order_id).with_for_update()
        )
        order = result.scalar_one()

        if order.amount_paid - refund_amount < 0:
            raise PaymentAmountExceeded("Refund would make order amount_paid negative")

        if payment.type == PaymentType.ACQUIRING:
            await self.bank.refund_payment(payment.bank_payment_id, refund_amount)

        payment.refunded_amount += refund_amount
        if payment.refunded_amount == payment.amount:
            payment.status = PaymentStatus.REFUNDED

        order.amount_paid -= refund_amount

        ledger = PaymentLedger(
            payment_id=payment.id,
            operation="refund",
            amount=refund_amount,
        )
        self.db.add(ledger)

        await self._update_order_status(order)
        await self.db.commit()
        return payment
        # refund_amount = amount or payment.amount
        #
        # result = await self.db.execute(
        #     select(Order).where(Order.id == payment.order_id).with_for_update()
        # )
        #
        # order: Order = result.scalar_one()
        #
        # if refund_amount > payment.amount:
        #     raise PaymentAmountExceeded()
        # if payment.type == PaymentType.ACQUIRING:
        #     await self.bank.refund_payment(payment.bank_payment_id, refund_amount)
        #
        # payment.status = PaymentStatus.REFUNDED
        # order.amount_paid -= refund_amount
        #
        # ledger = PaymentLedger(
        #     payment_id=payment.id,
        #     operation="refund",
        #     amount=refund_amount,
        # )
        #
        # self.db.add(ledger)
        #
        # await self._update_order_status(order)
        # await self.db.commit()
        # return payment

    async def confirm_bank_payment(self, payment: Payment):
        """
        Подтверждает платеж после webhook или background sync.
        """
        if payment.status == PaymentStatus.SUCCESS:
            return

        result = await self.db.execute(
            select(Order).where(Order.id == payment.order_id).with_for_update()
        )

        order: Order = result.scalar_one()

        payment.status = PaymentStatus.SUCCESS
        order.amount_paid += payment.amount

        ledger = PaymentLedger(
            payment_id=payment.id,
            operation="deposit",
            amount=payment.amount,
        )

        self.db.add(ledger)
        await self._update_order_status(order)
        await self.db.commit()

    async def _update_order_status(self, order: Order) -> None:
        """Обновляет статус оплаты заказа."""

        if order.amount_paid == 0:
            order.payment_status = OrderPaymentStatus.UNPAID
        elif order.amount_paid < order.amount_total:
            order.payment_status = OrderPaymentStatus.PARTIAL
        else:
            order.payment_status = OrderPaymentStatus.PAID

        order.version += 1
