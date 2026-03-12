import httpx
from decimal import Decimal

from config import ModelIDType, settings


class BankClient:
    """Клиент для взаимодействия с API банка."""

    def __init__(self):
        self.bank = settings.bank

    async def start_payment(self, order_id: ModelIDType, amount: Decimal) -> str:
        """Создает платеж в банке. Возвращает bank_payment_id."""

        async with httpx.AsyncClient(timeout=self.bank.TIMEOUT) as client:
            response = await client.post(
                f"{self.bank.BASE_URL}/acquiring_start",
                json={"order_id": str(order_id), "amount": float(amount)},
            )

        response.raise_for_status()

        data = response.json()

        return data["bank_payment_id"]

    async def check_payment(self, bank_payment_id: str) -> dict:
        """Проверяет статус платежа в банке."""

        async with httpx.AsyncClient(timeout=self.bank.TIMEOUT) as client:
            response = await client.post(
                f"{self.bank.BASE_URL}/acquiring_check",
                json={"bank_payment_id": bank_payment_id},
            )

        response.raise_for_status()
        return response.json()

    async def refund_payment(self, bank_payment_id: str, amount: Decimal):
        """
        Возврат платежа в банке.
        """

        async with httpx.AsyncClient(timeout=self.bank.TIMEOUT) as client:
            response = await client.post(
                f"{self.bank.BASE_URL}/acquiring_refund",
                json={
                    "bank_payment_id": bank_payment_id,
                    "amount": str(amount),
                },
            )

        response.raise_for_status()
        return response.json()
