import pytest
import httpx
from decimal import Decimal
from unittest.mock import AsyncMock

from src.services.bank_client import BankClient
from src.core.exceptions import BankAPIError

pytestmark = pytest.mark.asyncio


async def test_start_payment_success(mocker):
    mock_response = AsyncMock(spec=httpx.Response)
    mock_response.json.return_value = {"bank_payment_id": "bank_123"}
    mock_response.raise_for_status.return_value = None

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = mock_response
    mocker.patch("httpx.AsyncClient", return_value=mock_client)

    client = BankClient()
    bank_id = await client.start_payment(order_id="order-123", amount=Decimal("100.00"))

    assert bank_id == "bank_123"
    mock_client.post.assert_called_once()


async def test_start_payment_http_error(mocker):
    mock_response = AsyncMock(spec=httpx.Response)
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "error", request=AsyncMock(), response=mock_response
    )
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = mock_response
    mocker.patch("httpx.AsyncClient", return_value=mock_client)

    client = BankClient()
    with pytest.raises(BankAPIError):
        await client.start_payment(order_id="order-123", amount=Decimal("100.00"))
