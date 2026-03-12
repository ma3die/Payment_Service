from fastapi import FastAPI

from config import settings
from version import VERSION
from api.v1.payments_api import router as payment_router
from api.v1.bank_webhook import router as bank_webhook

apiv1 = FastAPI(title=settings.app.PROJECT_NAME, version=VERSION)

apiv1.include_router(router=payment_router)
apiv1.include_router(router=bank_webhook)
