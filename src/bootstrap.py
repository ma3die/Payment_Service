from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from core.exceptions import BaseAppException
from config import settings, logger
from api.v1.router import apiv1
from on_lifespan import on_startup, on_shutdown
from version import VERSION

PROJECT_NAME = settings.app.PROJECT_NAME
PROJECT_DESCRIPTION = settings.app.PROJECT_DESCRIPTION


def index_page():
    return f"{settings.app.PROJECT_NAME} {settings.app.ENVIRONMENT} v. {VERSION}"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await on_startup()
    yield
    await on_shutdown()


def create_app() -> FastAPI:
    app = FastAPI(
        title=PROJECT_NAME,
        description=PROJECT_DESCRIPTION,
        version=VERSION,
        lifespan=lifespan,
        docs_url="/docs",
        openapi_url="/docs.json"
    )

    @app.exception_handler(BaseAppException)
    async def base_app_exception_handler(request: Request, exc: BaseAppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail}
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"}
        )

    app.add_api_route("/", index_page)
    app.mount(settings.api.v1.prefix, apiv1)

    return app
