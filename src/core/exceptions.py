class BaseAppException(Exception):
    status_code: int = 400
    detail: str = ""

    def __init__(self, detail: str = None):
        if detail:
            self.detail = detail
        super().__init__(self.detail)


class OrderNotFound(BaseAppException):
    status_code = 404
    detail = "Order not found"


class PaymentNotFound(BaseAppException):
    status_code = 404
    detail = "Payment not found"


class PaymentAmountExceeded(BaseAppException):
    status_code = 400
    detail = "Payment amount exceeds allowed limit"


class InvalidPaymentState(BaseAppException):
    status_code = 409  # Conflict
    detail = "Invalid payment state for this operation"


class BankAPIError(BaseAppException):
    status_code = 502  # Bad Gateway
    detail = "Bank API error"
