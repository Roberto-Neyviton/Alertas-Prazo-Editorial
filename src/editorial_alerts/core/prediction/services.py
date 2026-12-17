import json
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from editorial_alerts.core.article.manager import ArticleManager
from editorial_alerts.core.article.schemas import ArticleSchemaOut
from editorial_alerts.core.editorial.manager import EditorialManager
from editorial_alerts.core.editorial.schemas import EditorialSchemaOut
from editorial_alerts.core.exceptions import (
    ModelEvaluationError,
    ResourceNotFoundError,
)
from editorial_alerts.core.prediction.manager import PredictionManager
from editorial_alerts.core.prediction.predict import (
    DEFAULT_MODEL_PATH,
    run_prediction,
)
from editorial_alerts.core.prediction.schemas import (
    PredictionSchemaIn,
    PredictionSchemaOut,
    PredictionTraceSchemaOut,
)


class PredictionService:
    def __init__(
        self,
        session: Session,
        *,
        model_path: Path = DEFAULT_MODEL_PATH,
    ) -> None:
        self._article_manager = ArticleManager(session)
        self._editorial_manager = EditorialManager(session)
        self._prediction_manager = PredictionManager(session)
        self._model_path = model_path

    def evaluate_update(
        self,
        payload: PredictionSchemaIn,
        *,
        raise_on_model_error: bool = False,
    ) -> PredictionTraceSchemaOut:
        update = self._editorial_manager.get_by_uuid(payload.editorial_update_uuid)
        if update is None:
            raise ResourceNotFoundError(
                f"Atualização editorial '{payload.editorial_update_uuid}' "
                "não encontrada."
            )

        article = self._article_manager.get_by_uuid(update.article_uuid)
        if article is None:
            raise ResourceNotFoundError(
                f"Matéria '{update.article_uuid}' vinculada à atualização "
                "não encontrada."
            )

        # Usa estritamente os 3 números guardados na atualização, sem recalcular prazo
        outcome = run_prediction(
            remaining_word_count=update.remaining_word_count,
            hours_until_deadline=update.hours_until_deadline,
            remaining_editorial_steps=update.remaining_editorial_steps,
            model_path=self._model_path,
        )

        serialized_result = (
            json.dumps(
                {"alert": outcome.alert, "risk_score": outcome.risk_score}
            )
            if outcome.status == "succeeded"
            else None
        )

        # Sempre grava a tentativa no SQLite (inclusive quando status == "failed")
        prediction = self._prediction_manager.create(
            editorial_update_uuid=update.uuid,
            origin=payload.origin,
            model_version=outcome.model_version,
            status=outcome.status,
            result=serialized_result,
            error_message=outcome.error_message,
        )

        if outcome.status == "failed" and raise_on_model_error:
            raise ModelEvaluationError(
                outcome.error_message or "Falha desconhecida ao avaliar modelo.",
                prediction_uuid=prediction.uuid,
            )

        return PredictionTraceSchemaOut(
            prediction=PredictionSchemaOut.model_validate(prediction),
            editorial_update=EditorialSchemaOut.model_validate(update),
            article=ArticleSchemaOut.model_validate(article),
        )

    def get_prediction_trace(
        self, prediction_uuid: UUID
    ) -> PredictionTraceSchemaOut:
        row = self._prediction_manager.get_trace_by_uuid(prediction_uuid)
        if row is None:
            raise ResourceNotFoundError(
                f"Predição '{prediction_uuid}' não encontrada."
            )
        prediction, update, article = row
        return PredictionTraceSchemaOut(
            prediction=PredictionSchemaOut.model_validate(prediction),
            editorial_update=EditorialSchemaOut.model_validate(update),
            article=ArticleSchemaOut.model_validate(article),
        )

    def list_history(
        self, *, article_uuid: UUID | None = None
    ) -> list[PredictionTraceSchemaOut]:
        if (
            article_uuid is not None
            and self._article_manager.get_by_uuid(article_uuid) is None
        ):
            raise ResourceNotFoundError(
                f"Matéria '{article_uuid}' não encontrada."
            )

        rows = self._prediction_manager.list_history(article_uuid=article_uuid)
        return [
            PredictionTraceSchemaOut(
                prediction=PredictionSchemaOut.model_validate(pred),
                editorial_update=EditorialSchemaOut.model_validate(upd),
                article=ArticleSchemaOut.model_validate(art),
            )
            for pred, upd, art in rows
        ]