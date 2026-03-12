from decimal import Decimal
from src.models.order import Order
from src.models.payment import Payment
from src.enums.payment import PaymentType, PaymentStatus


def test_create_payment_cash(client, session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("0"))
    session.add(order)
    session.commit()
    session.refresh(order)

    response = client.post(
        f"/api/v1/orders/{order.id}/payments",
        json={"amount": 50.0, "type": "cash"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["amount"] == 50.0
    assert data["status"] == "success"
    assert data["type"] == "cash"


def test_create_payment_exceeds(client, session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("0"))
    session.add(order)
    session.commit()

    response = client.post(
        f"/api/v1/orders/{order.id}/payments",
        json={"amount": 150.0, "type": "cash"}
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Payment amount exceeds allowed limit"


def test_refund_payment(client, session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("50.00"))
    payment = Payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        type=PaymentType.CASH,
        status=PaymentStatus.SUCCESS
    )
    session.add_all([order, payment])
    session.commit()

    response = client.post(f"/api/v1/payments/{payment.id}/refund")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "refunded"
