from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config import logger
from models.payment import Payment
from enums.payment import PaymentStatus
from services.bank_client import BankClient
from services.payment_service import PaymentService
from core.exceptions import BankAPIError


async def sync_bank_payments(db: AsyncSession):
    """
    Background worker синхронизации платежей с банком.
    """

    bank = BankClient()

    result = await db.execute(
        select(Payment).where(Payment.status == PaymentStatus.PENDING)
    )

    payments = result.scalars().all()

    for payment in payments:
        try:
            data = await bank.check_payment(payment.bank_payment_id)
            if data["status"] == "success":
                service = PaymentService(db)
                await service.confirm_bank_payment(payment)
        except BankAPIError as e:
            logger.error(f"Bank API error for payment {payment.id}: {e}")
            continue
        except Exception as e:
            logger.exception(f"Unexpected error for payment {payment.id}: {e}")
            continue
