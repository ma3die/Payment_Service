import pytest
from decimal import Decimal
from sqlalchemy import select

from src.models.order import Order
from src.models.payment import Payment
from src.models.idempotency_key import IdempotencyKey
from src.enums.payment import PaymentType, PaymentStatus, OrderPaymentStatus
from src.services.payment_service import PaymentService
from src.core.exceptions import OrderNotFound, PaymentAmountExceeded

pytestmark = pytest.mark.asyncio


async def test_create_cash_payment(session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("0"))
    session.add(order)
    await session.commit()
    await session.refresh(order)

    service = PaymentService(session)
    payment = await service.create_payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        payment_type=PaymentType.CASH
    )

    assert payment.id is not None
    assert payment.amount == Decimal("50.00")
    assert payment.type == PaymentType.CASH
    assert payment.status == PaymentStatus.SUCCESS
    assert payment.bank_payment_id is None

    await session.refresh(order)
    assert order.amount_paid == Decimal("50.00")
    assert order.payment_status == OrderPaymentStatus.PARTIAL


async def test_create_acquiring_payment(session, mock_bank_client):
    order = Order(amount_total=Decimal("200.00"), amount_paid=Decimal("0"))
    session.add(order)
    await session.commit()
    await session.refresh(order)

    service = PaymentService(session)
    service.bank = mock_bank_client

    payment = await service.create_payment(
        order_id=order.id,
        amount=Decimal("150.00"),
        payment_type=PaymentType.ACQUIRING
    )

    assert payment.status == PaymentStatus.PENDING
    assert payment.bank_payment_id == "test_bank_id_123"
    mock_bank_client.start_payment.assert_called_once_with(order.id, Decimal("150.00"))


async def test_create_payment_exceeds_order_amount(session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("0"))
    session.add(order)
    await session.commit()

    service = PaymentService(session)
    with pytest.raises(PaymentAmountExceeded):
        await service.create_payment(
            order_id=order.id,
            amount=Decimal("150.00"),
            payment_type=PaymentType.CASH
        )


async def test_create_payment_order_not_found(session):
    service = PaymentService(session)
    with pytest.raises(OrderNotFound):
        await service.create_payment(
            order_id="00000000-0000-0000-0000-000000000000",
            amount=Decimal("50.00"),
            payment_type=PaymentType.CASH
        )


async def test_create_payment_idempotency(session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("0"))
    session.add(order)
    await session.commit()
    await session.refresh(order)

    service = PaymentService(session)
    idempotency_key = "test-key-123"

    payment1 = await service.create_payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        payment_type=PaymentType.CASH,
        idempotency_key=idempotency_key
    )

    payment2 = await service.create_payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        payment_type=PaymentType.CASH,
        idempotency_key=idempotency_key
    )

    assert payment1.id == payment2.id

    result = await session.execute(
        select(IdempotencyKey).where(IdempotencyKey.key == idempotency_key)
    )
    key_record = result.scalar_one()
    assert key_record.response_body is not None


async def test_refund_full_payment(session, mock_bank_client):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("50.00"))
    payment = Payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        type=PaymentType.CASH,
        status=PaymentStatus.SUCCESS
    )
    session.add_all([order, payment])
    await session.commit()
    await session.refresh(payment)

    service = PaymentService(session)
    service.bank = mock_bank_client
    refunded = await service.refund_payment(payment_id=payment.id)

    await session.refresh(payment)
    await session.refresh(order)

    assert refunded.refunded_amount == Decimal("50.00")
    assert payment.status == PaymentStatus.REFUNDED
    assert order.amount_paid == Decimal("0")
    assert order.payment_status == OrderPaymentStatus.UNPAID


async def test_refund_partial_payment(session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("80.00"))
    payment = Payment(
        order_id=order.id,
        amount=Decimal("80.00"),
        type=PaymentType.CASH,
        status=PaymentStatus.SUCCESS,
        refunded_amount=Decimal("0")
    )
    session.add_all([order, payment])
    await session.commit()
    await session.refresh(payment)

    service = PaymentService(session)
    refunded = await service.refund_payment(payment_id=payment.id, amount=Decimal("30.00"))

    await session.refresh(payment)
    await session.refresh(order)

    assert refunded.refunded_amount == Decimal("30.00")
    assert payment.status == PaymentStatus.SUCCESS
    assert order.amount_paid == Decimal("50.00")
    assert order.payment_status == OrderPaymentStatus.PARTIAL


async def test_refund_exceeding_amount(session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("50.00"))
    payment = Payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        type=PaymentType.CASH,
        status=PaymentStatus.SUCCESS
    )
    session.add_all([order, payment])
    await session.commit()

    service = PaymentService(session)
    with pytest.raises(PaymentAmountExceeded):
        await service.refund_payment(payment_id=payment.id, amount=Decimal("60.00"))


async def test_confirm_bank_payment(session, mock_bank_client):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("0"))
    payment = Payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        type=PaymentType.ACQUIRING,
        status=PaymentStatus.PENDING,
        bank_payment_id="bank_id"
    )
    session.add_all([order, payment])
    await session.commit()
    await session.refresh(payment)

    service = PaymentService(session)
    service.bank = mock_bank_client
    await service.confirm_bank_payment(payment)

    await session.refresh(payment)
    await session.refresh(order)

    assert payment.status == PaymentStatus.SUCCESS
    assert order.amount_paid == Decimal("50.00")


async def test_confirm_bank_payment_idempotent(session):
    order = Order(amount_total=Decimal("100.00"), amount_paid=Decimal("0"))
    payment = Payment(
        order_id=order.id,
        amount=Decimal("50.00"),
        type=PaymentType.ACQUIRING,
        status=PaymentStatus.SUCCESS,
        bank_payment_id="bank_id"
    )
    session.add_all([order, payment])
    await session.commit()

    service = PaymentService(session)
    await service.confirm_bank_payment(payment)

    await session.refresh(order)
    assert order.amount_paid == Decimal("0")
