from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from editorial_alerts.core.article.models import Article
from editorial_alerts.core.editorial.models import EditorialUpdate
from editorial_alerts.core.prediction.models import Prediction


class PredictionManager:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(
        self,
        *,
        editorial_update_uuid: UUID,
        origin: str,
        model_version: str,
        status: str,
        result: str | None = None,
        error_message: str | None = None,
    ) -> Prediction:
        prediction = Prediction(
            editorial_update_uuid=editorial_update_uuid,
            origin=origin,
            model_version=model_version,
            status=status,
            result=result,
            error_message=error_message,
        )
        self._session.add(prediction)
        self._session.commit()
        self._session.refresh(prediction)
        return prediction

    def get_by_uuid(self, prediction_uuid: UUID) -> Prediction | None:
        stmt = select(Prediction).where(Prediction.uuid == prediction_uuid)
        return self._session.scalar(stmt)

    def get_trace_by_uuid(
        self, prediction_uuid: UUID
    ) -> tuple[Prediction, EditorialUpdate, Article] | None:
        stmt = (
            select(Prediction, EditorialUpdate, Article)
            .join(
                EditorialUpdate,
                Prediction.editorial_update_uuid == EditorialUpdate.uuid,
            )
            .join(Article, EditorialUpdate.article_uuid == Article.uuid)
            .where(Prediction.uuid == prediction_uuid)
        )
        row = self._session.execute(stmt).first()
        return tuple(row) if row is not None else None

    def list_history(
        self, *, article_uuid: UUID | None = None
    ) -> list[tuple[Prediction, EditorialUpdate, Article]]:
        stmt = (
            select(Prediction, EditorialUpdate, Article)
            .join(
                EditorialUpdate,
                Prediction.editorial_update_uuid == EditorialUpdate.uuid,
            )
            .join(Article, EditorialUpdate.article_uuid == Article.uuid)
            .order_by(Prediction.created_at.desc())
        )
        if article_uuid is not None:
            stmt = stmt.where(EditorialUpdate.article_uuid == article_uuid)

        rows = self._session.execute(stmt).all()
        return [tuple(row) for row in rows]