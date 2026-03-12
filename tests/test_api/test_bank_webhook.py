import pytest
from decimal import Decimal
from src.models.order import Order
from src.models.payment import Payment
from src.enums.payment import PaymentType, PaymentStatus


@pytest.mark.asyncio
async def test_webhook_success(client, session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("0"))
    payment = Payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        type=PaymentType.ACQUIRING,
        status=PaymentStatus.PENDING,
        bank_payment_id="bank_123"
    )
    session.add_all([order, payment])
    await session.commit()

    response = client.post(
        "/api/v1/bank/webhook",
        json={"bank_payment_id": "bank_123"}
    )
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

    await session.refresh(payment)
    assert payment.status == PaymentStatus.SUCCESS


def test_webhook_unknown_bank_id(client, session):
    response = client.post(
        "/api/v1/bank/webhook",
        json={"bank_payment_id": "unknown"}
    )
    assert response.status_code == 200
    assert response.json() == {"status": "ignored"}
