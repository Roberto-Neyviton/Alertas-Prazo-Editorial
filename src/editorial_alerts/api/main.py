from collections.abc import AsyncIterator, Generator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Body, Depends, FastAPI, Query, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from editorial_alerts.core.article.schemas import ArticleSchemaIn, ArticleSchemaOut
from editorial_alerts.core.article.services import ArticleService
from editorial_alerts.core.connections.database import DatabaseConnection
from editorial_alerts.core.editorial.schemas import (
    EditorialSchemaIn,
    EditorialSchemaOut,
)
from editorial_alerts.core.editorial.services import EditorialService
from editorial_alerts.core.exceptions import (
    InvalidDomainDataError,
    ModelEvaluationError,
    ResourceNotFoundError,
)
from editorial_alerts.core.prediction.schemas import (
    PredictionSchemaIn,
    PredictionTraceSchemaOut,
)
from editorial_alerts.core.prediction.services import PredictionService

db = DatabaseConnection()


def get_session() -> Generator[Session, None, None]:
    yield from db.get_session()


SessionDep = Annotated[Session, Depends(get_session)]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    global db
    if not db.has_engine():
        db = DatabaseConnection()
    db.create_tables()
    yield
    db.close()


app = FastAPI(
    title="Editorial Alerts API",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(ResourceNotFoundError)
async def resource_not_found_handler(
    request: Request, exc: ResourceNotFoundError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"error": "resource_not_found", "detail": str(exc)},
    )


@app.exception_handler(InvalidDomainDataError)
async def invalid_domain_data_handler(
    request: Request, exc: InvalidDomainDataError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": "invalid_domain_data", "detail": str(exc)},
    )


@app.exception_handler(ValidationError)
async def pydantic_validation_error_handler(
    request: Request, exc: ValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": "validation_error",
            "detail": jsonable_encoder(exc.errors()),
        },
    )


@app.exception_handler(RequestValidationError)
async def fastapi_validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": "request_validation_error",
            "detail": jsonable_encoder(exc.errors()),
        },
    )


@app.exception_handler(ModelEvaluationError)
async def model_evaluation_error_handler(
    request: Request, exc: ModelEvaluationError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_502_BAD_GATEWAY,
        content={
            "error": "model_evaluation_failed",
            "detail": str(exc),
            "prediction_uuid": str(exc.prediction_uuid),
        },
    )


@app.get("/articles", response_model=list[ArticleSchemaOut])
def list_articles(session: SessionDep) -> list[ArticleSchemaOut]:
    return ArticleService(session).list_articles()


@app.post(
    "/articles",
    response_model=ArticleSchemaOut,
    status_code=status.HTTP_201_CREATED,
)
def create_article(
    payload: ArticleSchemaIn,
    session: SessionDep,
) -> ArticleSchemaOut:
    return ArticleService(session).create_article(payload)


@app.get("/articles/{article_uuid}", response_model=ArticleSchemaOut)
def get_article(
    article_uuid: UUID,
    session: SessionDep,
) -> ArticleSchemaOut:
    return ArticleService(session).get_article(article_uuid)


@app.get("/articles/{article_uuid}/updates", response_model=list[EditorialSchemaOut])
def list_article_updates(
    article_uuid: UUID,
    session: SessionDep,
) -> list[EditorialSchemaOut]:
    return EditorialService(session).list_article_updates(article_uuid)


@app.post(
    "/updates",
    response_model=EditorialSchemaOut,
    status_code=status.HTTP_201_CREATED,
)
def create_update(
    payload: EditorialSchemaIn,
    session: SessionDep,
) -> EditorialSchemaOut:
    return EditorialService(session).register_update(payload)


@app.get("/updates/{update_uuid}", response_model=EditorialSchemaOut)
def get_update(
    update_uuid: UUID,
    session: SessionDep,
) -> EditorialSchemaOut:
    return EditorialService(session).get_update(update_uuid)


@app.post(
    "/predictions",
    response_model=PredictionTraceSchemaOut,
    status_code=status.HTTP_201_CREATED,
)
def create_prediction(
    editorial_update_uuid: Annotated[UUID, Body(embed=True)],
    session: SessionDep,
) -> PredictionTraceSchemaOut:
    payload = PredictionSchemaIn(
        editorial_update_uuid=editorial_update_uuid,
        origin="api",
    )
    return PredictionService(session).evaluate_update(
        payload=payload,
        raise_on_model_error=True,
    )


@app.post(
    "/updates/{update_uuid}/evaluate",
    response_model=PredictionTraceSchemaOut,
    status_code=status.HTTP_201_CREATED,
)
def evaluate_update_by_path(
    update_uuid: UUID,
    session: SessionDep,
) -> PredictionTraceSchemaOut:
    payload = PredictionSchemaIn(
        editorial_update_uuid=update_uuid,
        origin="api",
    )
    return PredictionService(session).evaluate_update(
        payload=payload,
        raise_on_model_error=True,
    )


@app.get("/predictions", response_model=list[PredictionTraceSchemaOut])
def list_predictions_history(
    session: SessionDep,
    article_uuid: Annotated[UUID | None, Query()] = None,
) -> list[PredictionTraceSchemaOut]:
    return PredictionService(session).list_history(article_uuid=article_uuid)


@app.get("/predictions/{prediction_uuid}", response_model=PredictionTraceSchemaOut)
def get_prediction_trace(
    prediction_uuid: UUID,
    session: SessionDep,
) -> PredictionTraceSchemaOut:
    return PredictionService(session).get_prediction_trace(prediction_uuid)
