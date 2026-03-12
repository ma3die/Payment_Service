from decimal import Decimal
from pydantic import BaseModel
from enums.payment import PaymentType

from config import ModelIDType


class PaymentCreate(BaseModel):
    """DTO для создания платежа."""

    amount: Decimal
    type: PaymentType


class PaymentResponse(BaseModel):
    """DTO ответа API."""

    id: ModelIDType
    order_id: ModelIDType
    amount: Decimal
    status: str
    type: str

    class Config:
        from_attributes = True
