from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from db.session import get_async_session
from models.payment import Payment
from enums.payment import PaymentStatus
from services.payment_service import PaymentService

router = APIRouter()


@router.post("/bank/webhook")
async def bank_webhook(
        data: dict,
        db: AsyncSession = Depends(get_async_session)
):
    """Webhook для обработки событий банка."""

    bank_payment_id = data["bank_payment_id"]

    result = await db.execute(
        select(Payment).where(Payment.bank_payment_id == bank_payment_id)
    )

    payment: Payment | None = result.scalar_one_or_none()

    if not payment:
        return {"status": "ignored"}

    if payment.status == PaymentStatus.SUCCESS:
        return {"status": "already_processed"}

    service = PaymentService(db)
    await service.confirm_bank_payment(payment)

    return {"status": "ok"}
