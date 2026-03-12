from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config import ModelIDType
from schemas.payment import PaymentCreate
from services.payment_service import PaymentService
from db.session import get_async_session

router = APIRouter()


@router.post("/orders/{order_id}/payments")
async def create_payment(
        order_id: ModelIDType,
        data: PaymentCreate,
        db: AsyncSession = Depends(get_async_session)
):
    """Endpoint создания платежа."""

    service = PaymentService(db)
    return await service.create_payment(
        order_id=order_id,
        amount=data.amount,
        payment_type=data.type,
    )


@router.post("/payments/{payment_id}/refund")
async def refund_payment(
        payment_id: ModelIDType,
        db: AsyncSession = Depends(get_async_session)
):
    """Endpoint возврата платежа."""

    service = PaymentService(db)
    return await service.refund_payment(payment_id=payment_id)
