from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status

from editorial_alerts.api.dependencies import SessionDep
from editorial_alerts.core.prediction.schemas import (
    PredictionSchemaIn,
    PredictionTraceSchemaOut,
)
from editorial_alerts.core.prediction.services import PredictionService

router = APIRouter(tags=["Predictions"])


@router.post(
    "/predictions",
    response_model=PredictionTraceSchemaOut,
    status_code=status.HTTP_201_CREATED,
)
def create_prediction(
    payload: PredictionSchemaIn,
    session: SessionDep,
) -> PredictionTraceSchemaOut:
    api_payload = payload.model_copy(update={"origin": "api"})
    return PredictionService(session).evaluate_update(
        payload=api_payload,
        raise_on_model_error=True,
    )


@router.post(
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


@router.get("/predictions", response_model=list[PredictionTraceSchemaOut])
def list_predictions_history(
    session: SessionDep,
    article_uuid: Annotated[UUID | None, Query()] = None,
) -> list[PredictionTraceSchemaOut]:
    return PredictionService(session).list_history(article_uuid=article_uuid)


@router.get(
    "/predictions/{prediction_uuid}",
    response_model=PredictionTraceSchemaOut,
)
def get_prediction_trace(
    prediction_uuid: UUID,
    session: SessionDep,
) -> PredictionTraceSchemaOut:
    return PredictionService(session).get_prediction_trace(prediction_uuid)
