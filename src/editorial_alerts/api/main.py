from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from editorial_alerts.api.articles_routes import router as articles_router
from editorial_alerts.api.dependencies import (
    close_database,
    get_session,
    init_database,
)
from editorial_alerts.api.handlers import register_exception_handlers
from editorial_alerts.api.predictions_routes import router as predictions_router
from editorial_alerts.api.updates_routes import router as updates_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_database()
    yield
    close_database()


def create_app() -> FastAPI:
    application = FastAPI(
        title="Editorial Alerts API",
        version="1.0.0",
        lifespan=lifespan,
    )
    register_exception_handlers(application)
    application.include_router(articles_router)
    application.include_router(updates_router)
    application.include_router(predictions_router)
    return application


app = create_app()

__all__ = ["app", "get_session"]
