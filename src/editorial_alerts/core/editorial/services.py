from uuid import UUID

from sqlalchemy.orm import Session

from editorial_alerts.core.article.manager import ArticleManager
from editorial_alerts.core.editorial.manager import EditorialManager
from editorial_alerts.core.editorial.schemas import (
    EditorialSchemaIn,
    EditorialSchemaOut,
)
from editorial_alerts.core.exceptions import ResourceNotFoundError


class EditorialService:
    def __init__(self, session: Session) -> None:
        self._article_manager = ArticleManager(session)
        self._editorial_manager = EditorialManager(session)

    def register_update(self, payload: EditorialSchemaIn) -> EditorialSchemaOut:
        article = self._article_manager.get_by_uuid(payload.article_uuid)
        if article is None:
            raise ResourceNotFoundError(
                "Não é possível registrar atualização: "
                f"matéria '{payload.article_uuid}' não existe."
            )

        update = self._editorial_manager.create(
            article_uuid=payload.article_uuid,
            remaining_word_count=payload.remaining_word_count,
            hours_until_deadline=payload.hours_until_deadline,
            remaining_editorial_steps=payload.remaining_editorial_steps,
        )
        return EditorialSchemaOut.model_validate(update)

    def get_update(self, update_uuid: UUID) -> EditorialSchemaOut:
        update = self._editorial_manager.get_by_uuid(update_uuid)
        if update is None:
            raise ResourceNotFoundError(
                f"Atualização editorial '{update_uuid}' não encontrada."
            )
        return EditorialSchemaOut.model_validate(update)

    def list_article_updates(self, article_uuid: UUID) -> list[EditorialSchemaOut]:
        if self._article_manager.get_by_uuid(article_uuid) is None:
            raise ResourceNotFoundError(
                f"Matéria '{article_uuid}' não encontrada."
            )
        updates = self._editorial_manager.list_by_article(article_uuid)
        return [EditorialSchemaOut.model_validate(item) for item in updates]